import socket
import time

from comtocom.domain.models import HostServiceConfig, SerialSettings
from comtocom.network.socket_frames import recv_frame, send_frame
from comtocom.protocol.frames import ControlFrame
from comtocom.runtime.host_runtime import HostRuntime
from comtocom.serial.real_serial import RealSerialPort


class FakeSerial:
    def __init__(self):
        self.written = []

    def read(self, size: int = 4096) -> bytes:
        return b""

    def write(self, payload: bytes) -> int:
        self.written.append(payload)
        return len(payload)

    def close(self) -> None:
        pass


def test_host_runtime_accepts_matching_handshake():
    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=9000,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerial(),
    )

    accepted, message = runtime.validate_handshake(
        baudrate=115200,
        data_bits=8,
        parity="N",
        stop_bits=1,
    )

    assert accepted is True
    assert message == ""


def test_host_runtime_rejects_when_busy():
    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=9000,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerial(),
    )
    runtime.mark_connected()

    accepted, message = runtime.validate_handshake(
        baudrate=115200,
        data_bits=8,
        parity="N",
        stop_bits=1,
    )

    assert accepted is False
    assert message == "串口已被占用"


def test_host_runtime_handles_socket_handshake_roundtrip():
    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=9000,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerial(),
    )
    left, right = socket.socketpair()
    try:
        send_frame(
            left,
            ControlFrame(
                command="handshake",
                payload={
                    "baudrate": 115200,
                    "data_bits": 8,
                    "parity": "N",
                    "stop_bits": 1,
                },
            ),
        )

        runtime.handle_handshake_socket(right)
        response = recv_frame(left)

        assert response.command == "handshake_result"
        assert response.payload["accepted"] is True
    finally:
        left.close()
        right.close()


def test_host_runtime_handshake_rejects_malformed_payload():
    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=9000,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerial(),
    )
    left, right = socket.socketpair()
    try:
        send_frame(
            left,
            ControlFrame(
                command="handshake",
                payload={"garbage": True},
            ),
        )

        runtime.handle_handshake_socket(right)
        response = recv_frame(left)

        assert response.command == "handshake_result"
        assert response.payload["accepted"] is False
        assert "无效" in response.payload["reason"]
    finally:
        left.close()
        right.close()


def test_real_serial_port_has_factory_classmethod():
    factory = RealSerialPort.from_host_config

    assert callable(factory)


def test_host_runtime_tcp_listen_and_handshake():
    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=0,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerial(),
    )

    runtime.start_listening()
    try:
        actual_port = runtime.listening_port
        assert actual_port > 0

        client = socket.create_connection(("127.0.0.1", actual_port), timeout=2)
        send_frame(
            client,
            ControlFrame(
                command="handshake",
                payload={"baudrate": 115200, "data_bits": 8, "parity": "N", "stop_bits": 1},
            ),
        )
        response = recv_frame(client)

        assert response.command == "handshake_result"
        assert response.payload["accepted"] is True
        client.close()
    finally:
        runtime.stop()
