from __future__ import annotations

from comtocom.domain.models import ClientConnectionConfig
from comtocom.network.client_session import ClientSessionState, build_handshake_payload


class ClientRuntime:
    """Client 端运行时，负责 TCP 连接管理与握手流程。"""

    def __init__(self, config: ClientConnectionConfig) -> None:
        """初始化 Client 运行时，保存连接配置并设置初始状态为 idle。"""
        self.config = config
        self.state = ClientSessionState(status="idle", virtual_port_name="")
        self.sock = None
        self.virtual_serial_port = None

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
        else:
            self.mark_failed(result.payload.get("reason", ""))
        return accepted

    def connect_and_handshake(self, sock) -> bool:
        """在已建立的 socket 上执行完整握手：发送请求并接收结果。"""
        self.send_handshake(sock)
        return self.receive_handshake_result(sock)

    def tcp_connect_and_handshake(self) -> bool:
        """创建 TCP 连接并执行握手，成功后保持 socket 打开以供后续桥接使用。"""
        import socket

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(5)
            sock.connect((self.config.host, self.config.port))
            success = self.connect_and_handshake(sock)
            if success:
                # 握手成功，保留 socket 供会话使用
                self.sock = sock
                return True
            # 握手失败，关闭连接
            sock.close()
            return False
        except (OSError, ConnectionError) as exc:
            # 网络连接失败或握手异常时标记失败
            self.mark_failed(str(exc))
            sock.close()
            return False

    def close_session(self) -> None:
        """关闭会话 socket 和虚拟串口，清理运行时状态。"""
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        if self.virtual_serial_port is not None:
            try:
                self.virtual_serial_port.close()
            except (OSError, AttributeError):
                pass
            self.virtual_serial_port = None

    def run_network_to_virtual_serial(self, sock) -> None:
        """持续从 socket 接收数据帧并写入虚拟串口，直到连接断开。"""
        from comtocom.network.socket_frames import recv_frame
        from comtocom.protocol.frames import DataFrame

        try:
            while True:
                # 接收网络数据帧
                frame = recv_frame(sock)
                if isinstance(frame, DataFrame):
                    # 将数据帧载荷写入虚拟串口
                    self.virtual_serial_port.write(frame.payload)
        except (ConnectionError, OSError):
            # 连接断开时退出循环
            pass

    def run_virtual_serial_to_network(self, sock) -> None:
        """持续从虚拟串口读取数据并封装为数据帧发送到 socket。"""
        from comtocom.runtime.bridge_worker import bridge_serial_to_network

        while True:
            # 从虚拟串口读取数据并发送到网络
            written = bridge_serial_to_network(sock, self.virtual_serial_port, "client_to_device")
            if written == 0:
                # 虚拟串口无数据，退出循环
                break
