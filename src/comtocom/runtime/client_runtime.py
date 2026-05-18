from __future__ import annotations

from comtocom.domain.models import ClientConnectionConfig
from comtocom.network.client_session import ClientSessionState, build_handshake_payload


class ClientRuntime:
    def __init__(self, config: ClientConnectionConfig) -> None:
        self.config = config
        self.state = ClientSessionState(status="idle", virtual_port_name="")

    def build_handshake_payload(self):
        return build_handshake_payload(self.config.serial)

    def mark_connected(self, virtual_port_name: str) -> ClientSessionState:
        self.state = self.state.connected(virtual_port_name)
        return self.state

    def mark_failed(self, message: str) -> ClientSessionState:
        self.state = self.state.failed(message)
        return self.state

    def send_handshake(self, sock) -> None:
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
        from comtocom.network.socket_frames import recv_frame

        result = recv_frame(sock)
        accepted = result.payload["accepted"]
        if accepted:
            self.mark_connected(self.config.virtual_port_name)
        else:
            self.mark_failed(result.payload.get("reason", ""))
        return accepted

    def connect_and_handshake(self, sock) -> bool:
        self.send_handshake(sock)
        return self.receive_handshake_result(sock)

    def tcp_connect_and_handshake(self) -> bool:
        import socket

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(5)
            sock.connect((self.config.host, self.config.port))
            return self.connect_and_handshake(sock)
        except (OSError, ConnectionError) as exc:
            self.mark_failed(str(exc))
            return False
        finally:
            sock.close()
