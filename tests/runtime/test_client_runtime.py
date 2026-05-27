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


class FakeVirtualSerialPort:
    """可读写的伪虚拟串口，用于 Client 双向桥接测试。"""

    def __init__(self):
        self.written = []
        self.payload = b""

    def write(self, payload: bytes) -> int:
        self.written.append(payload)
        return len(payload)

    def read(self, size: int = 4096) -> bytes:
        """返回预设载荷，第二次返回空字节。"""
        data, self.payload = self.payload, b""
        return data

    def close(self) -> None:
        pass


def test_client_runtime_writes_network_payload_into_virtual_serial():
    """验证网络数据帧载荷可被写入虚拟串口。"""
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
    runtime.virtual_serial_port = FakeVirtualSerialPort()

    left, right = socket.socketpair()
    try:
        # 预先发送数据帧到 socket
        send_frame(right, DataFrame(direction="device_to_client", payload=b"\x55"))

        # 运行 network→virtual serial 桥接
        worker = threading.Thread(target=runtime.run_network_to_virtual_serial, args=(left,), daemon=True)
        worker.start()
        worker.join(timeout=2)

        # 验证虚拟串口收到了数据
        assert runtime.virtual_serial_port.written == [b"\x55"]
    finally:
        left.close()
        right.close()


def test_client_runtime_reads_virtual_serial_and_sends_to_network():
    """验证虚拟串口数据可被读取并封装为 DataFrame 发送到 socket。"""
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
    vsp = FakeVirtualSerialPort()
    vsp.payload = b"\xAA\xBB"
    runtime.virtual_serial_port = vsp

    left, right = socket.socketpair()
    try:
        # 运行 virtual serial→network 桥接
        worker = threading.Thread(target=runtime.run_virtual_serial_to_network, args=(right,), daemon=True)
        worker.start()
        worker.join(timeout=2)

        # 从 socket 读取发送的数据帧
        frame = recv_frame(left)

        assert frame.direction == "client_to_device"
        assert frame.payload == b"\xAA\xBB"
    finally:
        left.close()
        right.close()


class FakeVirtualSerialAdapter:
    """伪虚拟串口适配器，用于测试 ClientRuntime 集成。"""

    def __init__(self):
        self.created_ports = []
        self.closed_ports = []

    def create_port(self, preferred_name: str):
        from comtocom.virtual_serial.base import VirtualPortHandle
        handle = VirtualPortHandle(
            display_name=f"/tmp/fake_{preferred_name}",
            system_name=f"/dev/fake_{preferred_name}",
            reader=None,
            writer=None,
        )
        self.created_ports.append(handle)
        return handle

    def close_port(self, handle) -> None:
        self.closed_ports.append(handle)


def test_client_runtime_creates_virtual_serial_on_connect():
    """tcp_connect_and_handshake 应调用平台工厂创建虚拟串口。"""
    import socket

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

    import threading
    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    adapter = FakeVirtualSerialAdapter()
    config = ClientConnectionConfig(
        name="A", host="127.0.0.1", port=port,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyTest", auto_assign_virtual_port=False,
        log_data=False, data_log_dir="",
    )
    runtime = ClientRuntime(config, virtual_adapter=adapter)

    try:
        success = runtime.tcp_connect_and_handshake()
        server_thread.join()

        assert success is True
        assert len(adapter.created_ports) == 1
        assert runtime.virtual_serial_port is not None
        assert runtime.virtual_serial_port.display_name == "/tmp/fake_ttyTest"
    finally:
        runtime.close_session()
        server.close()


def test_client_runtime_close_session_cleans_adapter():
    """close_session 应调用 adapter.close_port 清理虚拟串口。"""
    import socket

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

    import threading
    server_thread = threading.Thread(target=host_side)
    server_thread.start()

    adapter = FakeVirtualSerialAdapter()
    config = ClientConnectionConfig(
        name="A", host="127.0.0.1", port=port,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyTest", auto_assign_virtual_port=False,
        log_data=False, data_log_dir="",
    )
    runtime = ClientRuntime(config, virtual_adapter=adapter)

    success = runtime.tcp_connect_and_handshake()
    server_thread.join()
    server.close()

    assert success is True
    handle = runtime.virtual_serial_port

    runtime.close_session()

    assert handle in adapter.closed_ports
    assert runtime.virtual_serial_port is None
    assert runtime._virtual_adapter is None
