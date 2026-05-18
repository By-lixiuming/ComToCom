from comtocom.network.socket_frames import recv_frame, send_frame
from comtocom.protocol.frames import ControlFrame, encode_frame


class FakeSocket:
    def __init__(self, payload: bytes):
        self.payload = payload
        self.sent = b""

    def recv(self, size: int) -> bytes:
        chunk, self.payload = self.payload[:size], self.payload[size:]
        return chunk

    def sendall(self, data: bytes) -> None:
        self.sent += data


def test_send_frame_writes_encoded_bytes():
    sock = FakeSocket(b"")
    frame = ControlFrame(command="ok", payload={"accepted": True})

    send_frame(sock, frame)

    assert sock.sent == encode_frame(frame)


def test_recv_frame_reconstructs_control_frame():
    payload = encode_frame(ControlFrame(command="ok", payload={"accepted": True}))
    sock = FakeSocket(payload)

    frame = recv_frame(sock)

    assert frame.command == "ok"
    assert frame.payload["accepted"] is True
