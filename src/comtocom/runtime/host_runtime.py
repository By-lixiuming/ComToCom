from __future__ import annotations

import socket
import threading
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
        self._server_socket: socket.socket | None = None
        self._accept_thread: threading.Thread | None = None
        self._running = False
        self._listening_port: int = 0

    @property
    def listening_port(self) -> int:
        return self._listening_port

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

    def start_listening(self) -> None:
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind(("0.0.0.0", self.config.listen_port))
        self._listening_port = self._server_socket.getsockname()[1]
        self._server_socket.listen(1)
        self._running = True
        self._accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._accept_thread.start()

    def _accept_loop(self) -> None:
        while self._running:
            try:
                conn, _addr = self._server_socket.accept()
                with conn:
                    self.handle_handshake_socket(conn)
            except OSError:
                break

    def stop(self) -> None:
        self._running = False
        if self._server_socket:
            self._server_socket.close()
            self._server_socket = None
        if self._accept_thread and self._accept_thread.is_alive():
            self._accept_thread.join(timeout=2)
        self.mark_disconnected()
