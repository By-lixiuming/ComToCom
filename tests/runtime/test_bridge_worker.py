from comtocom.protocol.frames import DataFrame
from comtocom.runtime.bridge_worker import bridge_serial_to_network


class FakeSerialReader:
    def __init__(self, payload: bytes):
        self.payload = payload
        self.read_sizes = []

    def read(self, size: int = 4096) -> bytes:
        self.read_sizes.append(size)
        return self.payload


class FakeSocket:
    def __init__(self) -> None:
        self.sent = []


def test_bridge_serial_to_network_sends_data_frame(monkeypatch):
    serial_port = FakeSerialReader(b"\x10\x20")
    sock = FakeSocket()
    captured = []

    def fake_send_frame(target, frame):
        captured.append((target, frame))

    monkeypatch.setattr("comtocom.runtime.bridge_worker.send_frame", fake_send_frame)

    written = bridge_serial_to_network(sock, serial_port, "device_to_client")

    assert written == 2
    assert serial_port.read_sizes == [4096]
    assert captured[0][0] is sock
    assert isinstance(captured[0][1], DataFrame)
    assert captured[0][1].direction == "device_to_client"
    assert captured[0][1].payload == b"\x10\x20"
