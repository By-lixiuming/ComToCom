from __future__ import annotations

import os
import platform
import sys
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
    同时检测 socat 等工具创建的 PTY 虚拟串口。

    Windows 下先用 pyserial 扫描，再从注册表补充 com0com 等虚拟串口。
    """
    all_ports = comports()
    filtered = []
    for p in all_ports:
        if _is_useful_port(p):
            filtered.append(SerialPortInfo(device=p.device, description=p.description))

    # Linux 下额外扫描 PTY 虚拟串口（socat 等工具创建）
    if platform.system().lower() == "linux":
        existing_devices = {info.device for info in filtered}
        for pty_info in _scan_pty_devices():
            if pty_info.device not in existing_devices:
                filtered.append(pty_info)

    # Windows 下从注册表补充 pyserial 未检测到的虚拟串口（如 com0com）
    if platform.system().lower() == "windows":
        existing_devices = {info.device for info in filtered}
        for reg_info in _scan_windows_registry_ports():
            if reg_info.device not in existing_devices:
                filtered.append(reg_info)

    return filtered


def _scan_windows_registry_ports() -> list[SerialPortInfo]:
    """从 Windows 注册表 HARDWARE\\DEVICEMAP\\SERIALCOMM 读取所有 COM 端口。"""
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM")
    except OSError:
        return []

    result = []
    i = 0
    while True:
        try:
            name, value, _ = winreg.EnumValue(key, i)
            if isinstance(value, str) and value.startswith("COM"):
                # 从设备路径提取描述（如 \Device\VSerial_0 → com0com 虚拟串口）
                desc = name.split("\\")[-1] if "\\" in name else name
                result.append(SerialPortInfo(device=value, description=desc))
            i += 1
        except OSError:
            break
    winreg.CloseKey(key)
    return result


def _scan_pty_devices() -> list[SerialPortInfo]:
    """扫描 /dev/pts/ 下的 PTY 设备，排除当前终端自身的 PTY。"""
    pts_dir = "/dev/pts"
    if not os.path.isdir(pts_dir):
        return []

    # 获取当前终端的 PTY 编号，排除自身
    own_pts = None
    try:
        if sys.stdin.isatty():
            own_pts = os.ttyname(sys.stdin.fileno())
    except OSError:
        pass

    result = []
    for entry in sorted(os.listdir(pts_dir)):
        device = os.path.join(pts_dir, entry)
        # 排除当前终端自身
        if device == own_pts:
            continue
        # 只保留字符设备文件
        if not os.path.exists(device):
            continue
        result.append(SerialPortInfo(device=device, description="PTY 虚拟串口"))
    return result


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
