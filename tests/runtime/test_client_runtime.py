import socket
import threading
from unittest.mock import MagicMock, patch

from comtocom.domain.models import ClientConnectionConfig, SerialSettings
from comtocom.network.socket_frames import recv_frame, send_frame
from comtocom.protocol.frames import ControlFrame, DataFrame
from comtocom.runtime.bridge_worker import bridge_network_to_serial
from comtocom.runtime.client_runtime import ClientRuntime


class FakeSerialPort:
    def __init__(self):
        self.written = []

    def write(self, payload: bytes) -> int:
        self.written.append(payload)
        return len(payload)

    def read(self, size: int = 4096) -> bytes:
        return b""

    def close(self) -> None:
        pass


def _make_config(**overrides) -> ClientConnectionConfig:
    defaults = dict(
        name="A",
        host="127.0.0.1",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        input_port_name="COM30",
        virtual_port_name="COM31",
        log_data=False,
        data_log_dir="",
    )
    defaults.update(overrides)
    return ClientConnectionConfig(**defaults)


def test_bridge_network_to_serial_writes_payload_into_serial():
    port = FakeSerialPort()
    frame = DataFrame(direction="client_to_device", payload=b"\x01\x02")

    bridge_network_to_serial(frame, port)

    assert port.written == [b"\x01\x02"]


def test_client_runtime_builds_handshake_payload_from_config():
    runtime = ClientRuntime(_make_config())

    payload = runtime.build_handshake_payload()

    assert payload.baudrate == 115200
    assert payload.parity == "N"


def test_client_runtime_marks_connected_state():
    runtime = ClientRuntime(_make_config(virtual_port_name="COM10"))

    state = runtime.mark_connected("COM10")

    assert state.status == "connected"
    assert state.virtual_port_name == "COM10"


def test_client_runtime_connect_sends_handshake():
    runtime = ClientRuntime(_make_config())
    left, right = socket.socketpair()

    runtime.send_handshake(left)
    request = recv_frame(right)

    assert request.command == "handshake"
    assert request.payload["baudrate"] == 115200

    left.close()
    right.close()


def test_client_runtime_process_handshake_result():
    runtime = ClientRuntime(_make_config())
    left, right = socket.socketpair()

    send_frame(right, ControlFrame(command="handshake_result", payload={"accepted": True, "reason": ""}))
    accepted = runtime.receive_handshake_result(left)

    assert accepted is True
    assert runtime.state.status == "connected"

    left.close()
    right.close()


def test_client_runtime_handshake_over_socket():
    runtime = ClientRuntime(_make_config())
    left, right = socket.socketpair()

    def host_side():
        request = recv_frame(right)
        send_frame(
            right,
            ControlFrame(
                command="handshake_result",
                payload={"accepted": True, "reason": ""},
            ),
        )

    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    success = runtime.connect_and_handshake(left)
    server_thread.join()

    assert success is True
    assert runtime.state.status == "connected"


def test_client_runtime_keeps_socket_open_after_successful_handshake():
    """验证 tcp_connect_and_handshake 成功后 socket 保持打开。"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    port = server.getsockname()[1]
    server.listen(1)

    def host_side():
        conn, _addr = server.accept()
        recv_frame(conn)
        send_frame(conn, ControlFrame(command="handshake_result", payload={"accepted": True, "reason": ""}))
        return conn

    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    config = _make_config(port=port)
    runtime = ClientRuntime(config)

    with patch("comtocom.runtime.client_runtime.RealSerialPort") as MockSerial:
        MockSerial.return_value = FakeSerialPort()
        try:
            success = runtime.tcp_connect_and_handshake()
            server_thread.join()

            assert success is True
            assert runtime.state.status == "connected"
            assert runtime.sock is not None
        finally:
            runtime.close_session()
            server.close()


def test_client_runtime_tcp_connect_and_handshake():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    port = server.getsockname()[1]
    server.listen(1)

    def host_side():
        conn, _addr = server.accept()
        with conn:
            request = recv_frame(conn)
            send_frame(
                conn,
                ControlFrame(command="handshake_result", payload={"accepted": True, "reason": ""}),
            )

    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    config = _make_config(port=port)
    runtime = ClientRuntime(config)

    with patch("comtocom.runtime.client_runtime.RealSerialPort") as MockSerial:
        MockSerial.return_value = FakeSerialPort()
        success = runtime.tcp_connect_and_handshake()
        server_thread.join()
        server.close()

    assert success is True
    assert runtime.state.status == "connected"


class FakeVirtualSerialPort:
    """可读写的伪串口，用于 Client 双向桥接测试。"""

    def __init__(self):
        self.written = []
        self.payload = b""

    def write(self, payload: bytes) -> int:
        self.written.append(payload)
        return len(payload)

    def read(self, size: int = 4096) -> bytes:
        data, self.payload = self.payload, b""
        return data

    def close(self) -> None:
        pass


def test_client_runtime_writes_network_payload_into_serial():
    """验证网络数据帧载荷可被写入串口。"""
    runtime = ClientRuntime(_make_config())
    runtime.serial_port = FakeVirtualSerialPort()

    left, right = socket.socketpair()
    try:
        send_frame(right, DataFrame(direction="device_to_client", payload=b"\x55"))

        worker = threading.Thread(target=runtime.run_network_to_serial, args=(left,), daemon=True)
        worker.start()
        worker.join(timeout=2)

        assert runtime.serial_port.written == [b"\x55"]
    finally:
        left.close()
        right.close()


def test_client_runtime_reads_serial_and_sends_to_network():
    """验证串口数据可被读取并封装为 DataFrame 发送到 socket。"""
    runtime = ClientRuntime(_make_config())
    vsp = FakeVirtualSerialPort()
    vsp.payload = b"\xAA\xBB"
    runtime.serial_port = vsp

    left, right = socket.socketpair()
    try:
        worker = threading.Thread(target=runtime.run_serial_to_network, args=(right,), daemon=True)
        worker.start()
        worker.join(timeout=2)

        frame = recv_frame(left)

        assert frame.direction == "client_to_device"
        assert frame.payload == b"\xAA\xBB"
    finally:
        left.close()
        right.close()


def test_client_runtime_close_session_cleans_serial_port():
    """close_session 应关闭串口。"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    port = server.getsockname()[1]
    server.listen(1)

    def host_side():
        conn, _ = server.accept()
        with conn:
            recv_frame(conn)
            send_frame(conn, ControlFrame(command="handshake_result", payload={"accepted": True, "reason": ""}))

    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    config = _make_config(port=port)
    runtime = ClientRuntime(config)

    with patch("comtocom.runtime.client_runtime.RealSerialPort") as MockSerial:
        mock_port = FakeVirtualSerialPort()
        MockSerial.return_value = mock_port

        success = runtime.tcp_connect_and_handshake()
        server_thread.join()
        server.close()

        assert success is True
        assert runtime.serial_port is not None

        runtime.close_session()

        assert runtime.serial_port is None
        assert runtime.sock is None
