import socket
import threading

from comtocom.domain.models import ClientConnectionConfig, SerialSettings
from comtocom.network.socket_frames import recv_frame, send_frame
from comtocom.protocol.frames import ControlFrame, DataFrame
from comtocom.runtime.bridge_worker import bridge_network_to_serial
from comtocom.runtime.client_runtime import ClientRuntime


class FakeVirtualSerial:
    def __init__(self, port_name: str):
        self.port_name = port_name


class FakeSerialPort:
    def __init__(self):
        self.written = []

    def write(self, payload: bytes) -> int:
        self.written.append(payload)
        return len(payload)


def test_bridge_network_to_serial_writes_payload_into_serial():
    port = FakeSerialPort()
    frame = DataFrame(direction="client_to_device", payload=b"\x01\x02")

    bridge_network_to_serial(frame, port)

    assert port.written == [b"\x01\x02"]


def test_client_runtime_builds_handshake_payload_from_config():
    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)

    payload = runtime.build_handshake_payload()

    assert payload.baudrate == 115200
    assert payload.parity == "N"


def test_client_runtime_marks_connected_state():
    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)

    state = runtime.mark_connected("ttyC2C0")

    assert state.status == "connected"
    assert state.virtual_port_name == "ttyC2C0"


def test_client_runtime_connect_sends_handshake():
    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)
    left, right = socket.socketpair()

    runtime.send_handshake(left)
    request = recv_frame(right)

    assert request.command == "handshake"
    assert request.payload["baudrate"] == 115200

    left.close()
    right.close()


def test_client_runtime_process_handshake_result():
    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)
    left, right = socket.socketpair()

    send_frame(right, ControlFrame(command="handshake_result", payload={"accepted": True, "reason": ""}))
    accepted = runtime.receive_handshake_result(left)

    assert accepted is True
    assert runtime.state.status == "connected"

    left.close()
    right.close()


def test_client_runtime_handshake_over_socket():
    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)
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
    """验证 tcp_connect_and_handshake 成功后 socket 保持打开，不立即关闭。"""
    # 创建 TCP 服务端模拟 Host
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    port = server.getsockname()[1]
    server.listen(1)

    def host_side():
        """模拟 Host 端：接收握手请求并返回成功。"""
        conn, _addr = server.accept()
        recv_frame(conn)
        send_frame(conn, ControlFrame(command="handshake_result", payload={"accepted": True, "reason": ""}))
        # 不关闭连接，保持会话
        return conn

    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=port,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)

    try:
        success = runtime.tcp_connect_and_handshake()
        server_thread.join()

        assert success is True
        assert runtime.state.status == "connected"
        # socket 应保持打开（不再被 finally 关闭）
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

    config = ClientConnectionConfig(
        name="A",
        host="127.0.0.1",
        port=port,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyC2C0",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )
    runtime = ClientRuntime(config)

    success = runtime.tcp_connect_and_handshake()
    server_thread.join()
    server.close()

    assert success is True
    assert runtime.state.status == "connected"
