from __future__ import annotations

from comtocom.domain.models import ClientConnectionConfig
from comtocom.logging.service import LogService
from comtocom.network.client_session import ClientSessionState, build_handshake_payload


class ClientRuntime:
    """Client 端运行时，负责 TCP 连接管理与握手流程。"""

    def __init__(self, config: ClientConnectionConfig, virtual_adapter=None,
                 on_serial_data=None, on_network_data=None) -> None:
        """初始化 Client 运行时，保存连接配置并设置初始状态为 idle。"""
        self.config = config
        self.state = ClientSessionState(status="idle", virtual_port_name="")
        self.sock = None
        self.virtual_serial_port = None
        self._virtual_adapter = virtual_adapter
        self._on_serial_data = on_serial_data
        self._on_network_data = on_network_data
        # 根据配置决定是否启用数据日志
        self.log_service = self._create_log_service()

    def _create_log_service(self) -> LogService | None:
        """根据配置创建日志服务，未启用日志时返回 None。"""
        # 未启用数据日志时直接返回
        if not self.config.log_data:
            return None
        from pathlib import Path

        # 确定日志目录
        if self.config.data_log_dir:
            log_dir = Path(self.config.data_log_dir)
        else:
            log_dir = Path.home() / ".comtocom" / "logs"
        return LogService(
            runtime_log_path=log_dir / "runtime.log",
            data_log_dir=log_dir / "data",
            enable_data_log=True,
        )

    def build_handshake_payload(self):
        """根据配置构建握手请求载荷。"""
        return build_handshake_payload(self.config.serial)

    def mark_connected(self, virtual_port_name: str) -> ClientSessionState:
        """将会话状态更新为已连接，并保存虚拟串口名称。"""
        self.state = self.state.connected(virtual_port_name)
        return self.state

    def mark_failed(self, message: str) -> ClientSessionState:
        """将会话状态更新为失败，并记录失败原因。"""
        self.state = self.state.failed(message)
        return self.state

    def send_handshake(self, sock) -> None:
        """向服务端发送握手请求帧。"""
        from comtocom.network.socket_frames import send_frame
        from comtocom.protocol.frames import ControlFrame

        payload = self.build_handshake_payload()
        send_frame(
            sock,
            ControlFrame(
                command="handshake",
                payload={
                    "baudrate": payload.baudrate,
                    "data_bits": payload.data_bits,
                    "parity": payload.parity,
                    "stop_bits": payload.stop_bits,
                },
            ),
        )

    def receive_handshake_result(self, sock) -> bool:
        """接收并处理服务端的握手结果，根据结果更新会话状态。"""
        from comtocom.network.socket_frames import recv_frame

        result = recv_frame(sock)
        accepted = result.payload["accepted"]
        # 如果握手被接受则标记已连接，否则标记失败
        if accepted:
            self.mark_connected(self.config.virtual_port_name)
            # 记录握手成功
            if self.log_service is not None:
                self.log_service.write_runtime("握手成功，会话建立")
        else:
            reason = result.payload.get("reason", "")
            self.mark_failed(reason)
            # 记录握手失败
            if self.log_service is not None:
                self.log_service.write_runtime(f"握手失败: {reason}")
        return accepted

    def connect_and_handshake(self, sock) -> bool:
        """在已建立的 socket 上执行完整握手：发送请求并接收结果。"""
        self.send_handshake(sock)
        return self.receive_handshake_result(sock)

    def tcp_connect_and_handshake(self) -> bool:
        """创建虚拟串口、TCP 连接并执行握手。"""
        import socket
        from comtocom.virtual_serial.factory import create_virtual_serial
        from pathlib import Path

        # 创建虚拟串口适配器（如果未注入则使用平台工厂）
        if self._virtual_adapter is None:
            runtime_dir = Path.home() / ".comtocom" / "ports"
            self._virtual_adapter = create_virtual_serial(runtime_dir)

        # 创建虚拟串口
        preferred_name = self.config.virtual_port_name or "auto"
        handle = self._virtual_adapter.create_port(preferred_name)
        self.virtual_serial_port = handle

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(5)
            sock.connect((self.config.host, self.config.port))
            success = self.connect_and_handshake(sock)
            if success:
                self.sock = sock
                # 用实际端口名更新状态
                self.state = self.state.connected(handle.display_name)
                # 启动双向桥接线程
                import threading
                threading.Thread(target=self.run_network_to_virtual_serial, args=(sock,), daemon=True).start()
                threading.Thread(target=self.run_virtual_serial_to_network, args=(sock,), daemon=True).start()
                return True
            sock.close()
            # 握手失败，清理虚拟串口
            self._virtual_adapter.close_port(handle)
            self.virtual_serial_port = None
            return False
        except (OSError, ConnectionError) as exc:
            self.mark_failed(str(exc))
            sock.close()
            # 连接失败，清理虚拟串口
            self._virtual_adapter.close_port(handle)
            self.virtual_serial_port = None
            return False

    def send_to_virtual_serial(self, data: bytes) -> int:
        """手动发送数据到物理机真实串口（通过网络转发）。"""
        if self.sock:
            from comtocom.network.socket_frames import send_frame
            from comtocom.protocol.frames import DataFrame
            send_frame(self.sock, DataFrame(direction="client_to_device", payload=data))
            if self._on_serial_data:
                self._on_serial_data(data, "Tx")
            return len(data)
        return 0

    def send_to_network(self, data: bytes) -> None:
        """手动通过 TCP 发送数据给对端。"""
        from comtocom.network.socket_frames import send_frame
        from comtocom.protocol.frames import DataFrame

        if self.sock:
            send_frame(self.sock, DataFrame(direction="debug_send", payload=data))
            if self._on_network_data:
                self._on_network_data(data)

    def close_session(self) -> None:
        """关闭会话 socket 和虚拟串口，清理运行时状态。"""
        if self.log_service is not None:
            self.log_service.write_runtime("会话结束")
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        if self.virtual_serial_port is not None and self._virtual_adapter is not None:
            try:
                self._virtual_adapter.close_port(self.virtual_serial_port)
            except (OSError, AttributeError):
                pass
            self.virtual_serial_port = None
            self._virtual_adapter = None

    def run_network_to_virtual_serial(self, sock) -> None:
        """持续从 socket 接收数据帧并写入虚拟串口，直到连接断开。"""
        from comtocom.network.socket_frames import recv_frame
        from comtocom.protocol.frames import DataFrame
        from comtocom.runtime.bridge_worker import bridge_network_to_serial

        try:
            while True:
                frame = recv_frame(sock)
                if isinstance(frame, DataFrame):
                    bridge_network_to_serial(frame, self.virtual_serial_port, self.log_service)
                    if self._on_network_data:
                        self._on_network_data(frame.payload, "Rx")
                    if self._on_serial_data:
                        self._on_serial_data(frame.payload, "Tx")
        except (ConnectionError, OSError):
            pass

    def run_virtual_serial_to_network(self, sock) -> None:
        """持续从虚拟串口读取数据并封装为数据帧发送到 socket。"""
        import time
        from comtocom.network.socket_frames import send_frame
        from comtocom.protocol.frames import DataFrame

        while True:
            if self.virtual_serial_port is None:
                break
            payload = self.virtual_serial_port.read(4096)
            if not payload:
                time.sleep(0.01)
                continue
            if self.log_service:
                self.log_service.write_data("client_to_device", payload)
            if self._on_serial_data:
                self._on_serial_data(payload, "Rx")
            send_frame(sock, DataFrame(direction="client_to_device", payload=payload))
