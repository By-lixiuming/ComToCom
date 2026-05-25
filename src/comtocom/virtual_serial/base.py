from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class VirtualPortHandle:
    """虚拟串口句柄，包含显示名称和系统级名称。"""
    display_name: str
    system_name: str
