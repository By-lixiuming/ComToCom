from __future__ import annotations

from comtocom.protocol.frames import ControlFrame, DataFrame, HEADER, decode_frame, encode_frame


class SocketLike:
    def recv(self, size: int) -> bytes: ...
    def sendall(self, data: bytes) -> None: ...


def _recv_exact(sock: SocketLike, size: int) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = sock.recv(remaining)
        if chunk == b"":
            raise ConnectionError("socket closed")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def send_frame(sock: SocketLike, frame: ControlFrame | DataFrame) -> None:
    sock.sendall(encode_frame(frame))


def recv_frame(sock: SocketLike) -> ControlFrame | DataFrame:
    header = _recv_exact(sock, HEADER.size)
    body_length = HEADER.unpack(header)[1]
    body = _recv_exact(sock, body_length)
    return decode_frame(header + body)
