from __future__ import annotations

from dataclasses import dataclass

from serial.tools.list_ports import comports


@dataclass(frozen=True, slots=True)
class SerialPortInfo:
    """扫描到的串口信息。"""
    device: str
    description: str


def scan_serial_ports() -> list[SerialPortInfo]:
    """扫描当前系统可用的串口，返回端口信息列表。"""
    return [
        SerialPortInfo(device=p.device, description=p.description)
        for p in comports()
    ]
