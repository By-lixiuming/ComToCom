import socket
import threading

from comtocom.domain.models import HostServiceConfig, SerialSettings
from comtocom.network.socket_frames import recv_frame, send_frame
from comtocom.protocol.frames import ControlFrame, DataFrame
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


def test_host_runtime_keeps_connection_open_after_handshake():
    """验证握手成功后 socket 保持打开，数据帧可被转发到串口。"""
    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=0,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerial(),
    )

    left, right = socket.socketpair()
    try:
        # 模拟运行状态（在真实使用中由 start_listening 设置）
        runtime._running = True

        # 先发送握手帧和数据帧（socketpair 有缓冲区，不会阻塞）
        send_frame(
            left,
            ControlFrame(
                command="handshake",
                payload={"baudrate": 115200, "data_bits": 8, "parity": "N", "stop_bits": 1},
            ),
        )
        send_frame(left, DataFrame(direction="client_to_device", payload=b"\x01"))

        # 在后台线程中处理会话
        worker = threading.Thread(target=runtime.handle_session_socket, args=(right,), daemon=True)
        worker.start()

        # 读取握手响应
        response = recv_frame(left)
        assert response.payload["accepted"] is True

        # 等待会话线程处理完数据帧
        worker.join(timeout=2)

        # 验证串口收到了数据
        assert runtime.serial_port.written == [b"\x01"]
    finally:
        left.close()
        right.close()


class FakeSerialWithRead(FakeSerial):
    """带有可读数据的伪串口，用于测试 serial→network 方向。"""

    def __init__(self, payload: bytes):
        super().__init__()
        self.payload = payload

    def read(self, size: int = 4096) -> bytes:
        """返回预设载荷，第二次返回空字节以退出循环。"""
        data, self.payload = self.payload, b""
        return data


def test_host_runtime_forwards_serial_data_to_network():
    """验证 _serial_read_loop 读到串口数据后自动转发到 TCP 会话。"""
    serial_data_calls = []
    network_data_calls = []

    runtime = HostRuntime(
        HostServiceConfig(
            name="host",
            serial_port="COM3",
            listen_port=0,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        ),
        serial_factory=lambda config: FakeSerialWithRead(b"\xAA\xBB"),
        on_serial_data=lambda payload, direction: serial_data_calls.append((payload, direction)),
        on_network_data=lambda payload, direction: network_data_calls.append((payload, direction)),
    )
    runtime._running = True
    runtime.serial_port = runtime.open_serial()

    left, right = socket.socketpair()
    try:
        # 模拟 Client 已连接：设置 session socket
        runtime._session_conn = right
        # 运行 _serial_read_loop，它会读串口数据并转发到 session socket
        worker = threading.Thread(target=runtime._serial_read_loop, daemon=True)
        worker.start()
        worker.join(timeout=2)

        # 从 socket 读取发送的数据帧
        frame = recv_frame(left)

        assert frame.direction == "device_to_client"
        assert frame.payload == b"\xAA\xBB"
        # UI 回调应被触发
        assert (b"\xAA\xBB", "Rx") in serial_data_calls
        # 网络回调应被触发
        assert (b"\xAA\xBB", "Tx") in network_data_calls
    finally:
        runtime._running = False
        left.close()
        right.close()
