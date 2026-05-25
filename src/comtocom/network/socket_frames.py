from __future__ import annotations

from comtocom.protocol.frames import ControlFrame, DataFrame, HEADER, decode_frame, encode_frame


class SocketLike:
    def recv(self, size: int) -> bytes: ...
    def sendall(self, data: bytes) -> None: ...


def _recv_exact(sock: SocketLike, size: int) -> bytes:
    """从 socket 精确读取指定字节数，不足则持续接收直到收满为止。"""
    chunks: list[bytes] = []
    remaining = size
    # 循环接收，直到收满 size 字节
    while remaining > 0:
        chunk = sock.recv(remaining)
        # 如果收到空字节，说明对端已关闭连接
        if chunk == b"":
            raise ConnectionError("socket closed")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def send_frame(sock: SocketLike, frame: ControlFrame | DataFrame) -> None:
    """将帧编码后通过 socket 发送。"""
    sock.sendall(encode_frame(frame))


def recv_frame(sock: SocketLike) -> ControlFrame | DataFrame:
    """从 socket 接收一帧数据：先读固定头，再根据头中声明的体长度读取帧体，最后解码。"""
    header = _recv_exact(sock, HEADER.size)
    body_length = HEADER.unpack(header)[1]
    body = _recv_exact(sock, body_length)
    return decode_frame(header + body)
