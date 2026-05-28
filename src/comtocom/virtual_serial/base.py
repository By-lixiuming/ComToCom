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

    def read(self, size: int = 4096) -> bytes:
        """从虚拟串口读取数据。"""
        if self.reader:
            return self.reader.read(size)
        return b""

    def write(self, data: bytes) -> int:
        """向虚拟串口写入数据。"""
        if self.writer:
            return self.writer.write(data)
        return 0
