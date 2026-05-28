from __future__ import annotations

import platform
from dataclasses import dataclass

from serial.tools.list_ports import comports


@dataclass(frozen=True, slots=True)
class SerialPortInfo:
    """扫描到的串口信息。"""
    device: str
    description: str


def scan_serial_ports() -> list[SerialPortInfo]:
    """扫描当前系统可用的串口，过滤掉空闲的硬件 UART 端口。

    Linux 下 /dev/ttyS* 通常是主板内置 UART，大多没有外接设备，
    默认只返回 USB 串口（ttyUSB*、ttyACM*）和有实际硬件 ID 的端口。
    """
    all_ports = comports()
    filtered = []
    for p in all_ports:
        if _is_useful_port(p):
            filtered.append(SerialPortInfo(device=p.device, description=p.description))
    return filtered


def _is_useful_port(port) -> bool:
    """判断端口是否值得显示给用户。"""
    device = port.device
    # Windows 和 macOS 端口通常都有用，全部保留
    if platform.system().lower() != "linux":
        return True
    # Linux: USB 串口设备始终保留
    if "/ttyUSB" in device or "/ttyACM" in device:
        return True
    # 有实际硬件 ID 的端口保留（排除 hwid=n/a 的空闲 UART）
    if port.hwid and port.hwid != "n/a":
        return True
    return False
