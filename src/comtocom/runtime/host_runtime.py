from __future__ import annotations

from collections.abc import Callable
from typing import Any

from comtocom.domain.models import HostServiceConfig
from comtocom.network.host_server import HandshakeRequest, HostSessionPolicy


class HostRuntime:
    def __init__(self, config: HostServiceConfig, serial_factory: Callable[[HostServiceConfig], Any]):
        self.config = config
        self.serial_factory = serial_factory
        self.policy = HostSessionPolicy(config)
        self.serial_port = None

    def open_serial(self):
        if self.serial_port is None:
            self.serial_port = self.serial_factory(self.config)
        return self.serial_port

    def validate_handshake(self, *, baudrate: int, data_bits: int, parity: str, stop_bits: int) -> tuple[bool, str]:
        request = HandshakeRequest(
            baudrate=baudrate,
            data_bits=data_bits,
            parity=parity,
            stop_bits=stop_bits,
        )
        return self.policy.validate(request)

    def mark_connected(self) -> None:
        self.policy.active_connection = True

    def mark_disconnected(self) -> None:
        self.policy.active_connection = False

    def handle_handshake_socket(self, sock) -> None:
        from comtocom.network.socket_frames import recv_frame, send_frame
        from comtocom.protocol.frames import ControlFrame

        request_frame = recv_frame(sock)
        payload = request_frame.payload
        try:
            accepted, reason = self.validate_handshake(
                baudrate=payload["baudrate"],
                data_bits=payload["data_bits"],
                parity=payload["parity"],
                stop_bits=payload["stop_bits"],
            )
        except (KeyError, TypeError):
            accepted, reason = False, "无效的握手请求"
        response = ControlFrame(command="handshake_result", payload={"accepted": accepted, "reason": reason})
        send_frame(sock, response)
