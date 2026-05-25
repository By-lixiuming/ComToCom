"""通信协议帧定义与编解码模块。

定义控制帧（ControlFrame）和数据帧（DataFrame）的结构，
以及二进制帧的编码与解码逻辑。
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass

# 帧头格式：1 字节类型 + 4 字节无符号整型 body 长度
HEADER = struct.Struct("!BI")
# 帧类型常量，避免魔法数字
TYPE_CONTROL = 1
TYPE_DATA = 2


@dataclass(slots=True)
class ControlFrame:
    """控制帧，用于握手、状态同步等信令交互。"""
    command: str
    payload: dict


@dataclass(slots=True)
class DataFrame:
    """数据帧，承载串口字节流在两个方向的转发。"""
    direction: str
    payload: bytes


def encode_frame(frame: ControlFrame | DataFrame) -> bytes:
    """将帧对象编码为二进制字节序列，头部为类型+长度，后接 JSON body。"""
    # 控制帧：command + payload 序列化为 JSON
    if isinstance(frame, ControlFrame):
        body = json.dumps({"command": frame.command, "payload": frame.payload}).encode("utf-8")
        return HEADER.pack(TYPE_CONTROL, len(body)) + body

    # 数据帧：direction + payload(hex) 序列化为 JSON
    body = json.dumps({"direction": frame.direction, "payload": frame.payload.hex()}).encode("utf-8")
    return HEADER.pack(TYPE_DATA, len(body)) + body


def decode_frame(buffer: bytes) -> ControlFrame | DataFrame:
    """从二进制字节序列解码为帧对象，根据头部类型字段区分控制帧与数据帧。"""
    frame_type, body_length = HEADER.unpack(buffer[: HEADER.size])
    body = json.loads(buffer[HEADER.size : HEADER.size + body_length].decode("utf-8"))

    # 根据帧类型还原为对应的数据类
    if frame_type == TYPE_CONTROL:
        return ControlFrame(command=body["command"], payload=body["payload"])

    # 数据帧需要将 hex 还原回原始字节
    return DataFrame(direction=body["direction"], payload=bytes.fromhex(body["payload"]))
