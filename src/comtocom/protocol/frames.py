from __future__ import annotations

import json
import struct
from dataclasses import dataclass

HEADER = struct.Struct("!BI")
TYPE_CONTROL = 1
TYPE_DATA = 2


@dataclass(slots=True)
class ControlFrame:
    command: str
    payload: dict


@dataclass(slots=True)
class DataFrame:
    direction: str
    payload: bytes


def encode_frame(frame: ControlFrame | DataFrame) -> bytes:
    if isinstance(frame, ControlFrame):
        body = json.dumps({"command": frame.command, "payload": frame.payload}).encode("utf-8")
        return HEADER.pack(TYPE_CONTROL, len(body)) + body

    body = json.dumps({"direction": frame.direction, "payload": frame.payload.hex()}).encode("utf-8")
    return HEADER.pack(TYPE_DATA, len(body)) + body


def decode_frame(buffer: bytes) -> ControlFrame | DataFrame:
    frame_type, body_length = HEADER.unpack(buffer[: HEADER.size])
    body = json.loads(buffer[HEADER.size : HEADER.size + body_length].decode("utf-8"))

    if frame_type == TYPE_CONTROL:
        return ControlFrame(command=body["command"], payload=body["payload"])

    return DataFrame(direction=body["direction"], payload=bytes.fromhex(body["payload"]))
