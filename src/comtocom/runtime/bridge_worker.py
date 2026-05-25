from __future__ import annotations

from comtocom.protocol.frames import DataFrame


def bridge_network_to_serial(frame: DataFrame, serial_port) -> int:
    """将网络数据帧的载荷写入串口，返回写入的字节数。"""
    return serial_port.write(frame.payload)
