from __future__ import annotations

import socket

from comtocom.protocol.frames import ControlFrame, DataFrame, HEADER, decode_frame, encode_frame


class SocketLike:
    def recv(self, size: int) -> bytes: ...
    def sendall(self, data: bytes) -> None: ...


def configure_session_socket(sock: socket.socket, timeout: float = 60.0) -> None:
    """配置会话 socket：启用 TCP keepalive + 读超时，及时检测死连接。"""
    # 读超时：recv 超时后抛 TimeoutError，桥接线程可捕获并退出
    sock.settimeout(timeout)
    # TCP keepalive：OS 层探活，防止半开连接长期阻塞
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    if hasattr(socket, "TCP_KEEPIDLE"):
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 30)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 10)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 3)
    elif hasattr(socket, "IOCTL_KEEPALIVE_VALS"):
        # Windows: 通过 SIO_KEEPALIVE_VALS 设置（30s 空闲，10s 间隔，3 次探测）
        import struct
        sock.ioctl(
            socket.IOCTL_KEEPALIVE_VALS,
            struct.pack("III", 1, 30000, 10000),
        )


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
