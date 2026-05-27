from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO


@dataclass(slots=True)
class VirtualPortHandle:
    """虚拟串口句柄，包含显示名称、系统级名称和可读写接口。"""
    display_name: str
    system_name: str
    reader: BinaryIO | None = None
    writer: BinaryIO | None = None
