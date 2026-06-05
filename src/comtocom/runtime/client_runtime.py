from __future__ import annotations

from comtocom.domain.models import ClientConnectionConfig
from comtocom.logging.service import LogService
from comtocom.network.client_session import ClientSessionState, build_handshake_payload
from comtocom.serial.real_serial import RealSerialPort


class ClientRuntime:
    """Client 端运行时，负责 TCP 连接管理与握手流程。"""

    def __init__(self, config: ClientConnectionConfig,
                 on_serial_data=None, on_network_data=None) -> None:
        """初始化 Client 运行时，保存连接配置并设置初始状态为 idle。"""
        self.config = config
        self.state = ClientSessionState(status="idle", virtual_port_name="")
        self.sock = None
        self.serial_port: RealSerialPort | None = None
        self._on_serial_data = on_serial_data
        self._on_network_data = on_network_data
        self.log_service = self._create_log_service()

    def _create_log_service(self) -> LogService | None:
        """根据配置创建日志服务，未启用日志时返回 None。"""
        if not self.config.log_data:
            return None
        from pathlib import Path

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

    def mark_connected(self, port_name: str) -> ClientSessionState:
        """将会话状态更新为已连接，并保存串口名称。"""
        self.state = self.state.connected(port_name)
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
        if accepted:
            self.mark_connected(self.config.virtual_port_name)
            if self.log_service is not None:
                self.log_service.write_runtime("握手成功，会话建立")
        else:
            reason = result.payload.get("reason", "")
            self.mark_failed(reason)
            if self.log_service is not None:
                self.log_service.write_runtime(f"握手失败: {reason}")
        return accepted

    def connect_and_handshake(self, sock) -> bool:
        """在已建立的 socket 上执行完整握手：发送请求并接收结果。"""
        self.send_handshake(sock)
        return self.receive_handshake_result(sock)

    def tcp_connect_and_handshake(self) -> bool:
        """打开用户选定的串口、TCP 连接并执行握手。"""
        import socket

        # 直接用 pyserial 打开用户选定的虚拟串口
        self.serial_port = RealSerialPort(
            port=self.config.virtual_port_name,
            settings=self.config.serial,
        )

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(5)
            sock.connect((self.config.host, self.config.port))
            success = self.connect_and_handshake(sock)
            if success:
                self.sock = sock
                self.state = self.state.connected(self.config.virtual_port_name)
                # 配置 socket keepalive + 超时，及时检测死连接
                from comtocom.network.socket_frames import configure_session_socket
                configure_session_socket(sock)
                if self.log_service:
                    self.log_service.write_runtime(
                        f"TCP 连接成功, 转发串口={self.config.virtual_port_name}, 启动桥接线程"
                    )
                import threading
                threading.Thread(target=self.run_network_to_serial, args=(sock,), daemon=True).start()
                threading.Thread(target=self.run_serial_to_network, args=(sock,), daemon=True).start()
                return True
            sock.close()
            self.serial_port.close()
            self.serial_port = None
            return False
        except (OSError, ConnectionError) as exc:
            self.mark_failed(str(exc))
            sock.close()
            self.serial_port.close()
            self.serial_port = None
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
        """关闭会话 socket 和串口，清理运行时状态。"""
        if self.log_service is not None:
            self.log_service.write_runtime("会话结束")
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        if self.serial_port is not None:
            try:
                self.serial_port.close()
            except OSError:
                pass
            self.serial_port = None

    def run_network_to_serial(self, sock) -> None:
        """死循环从 socket 接收数据帧并写入转发串口，仅在连接真正断开时退出。"""
        from comtocom.network.socket_frames import recv_frame
        from comtocom.protocol.frames import DataFrame
        from comtocom.runtime.bridge_worker import bridge_network_to_serial

        while True:
            try:
                frame = recv_frame(sock)
            except TimeoutError:
                # 读超时不代表连接断开，继续等待
                continue
            except (ConnectionError, OSError) as exc:
                if self.log_service:
                    self.log_service.write_runtime(f"TCP 连接断开: {exc}")
                break
            if isinstance(frame, DataFrame):
                n = bridge_network_to_serial(frame, self.serial_port, self.log_service)
                if self._on_network_data:
                    self._on_network_data(frame.payload, "[TCP←]")
                if self._on_serial_data:
                    self._on_serial_data(frame.payload, f"[串口→{n}B]")

    def run_serial_to_network(self, sock) -> None:
        """死循环持续读取转发串口，读到数据后通过 TCP 发送给物理机。"""
        import time
        from comtocom.network.socket_frames import send_frame
        from comtocom.protocol.frames import DataFrame

        try:
            while True:
                if self.serial_port is None:
                    break
                try:
                    payload = self.serial_port.read(4096)
                except Exception:
                    break
                if not payload:
                    time.sleep(0.001)
                    continue
                if self.log_service:
                    self.log_service.write_data("forward_to_host", payload)
                if self._on_serial_data:
                    self._on_serial_data(payload, "[串口←]")
                send_frame(sock, DataFrame(direction="client_to_device", payload=payload))
                if self._on_network_data:
                    self._on_network_data(payload, "[TCP→]")
        except (ConnectionError, OSError) as exc:
            if self.log_service:
                self.log_service.write_runtime(f"串口→网络线程退出: {exc}")
