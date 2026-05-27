from __future__ import annotations

from comtocom.network.socket_frames import send_frame
from comtocom.protocol.frames import DataFrame


def bridge_network_to_serial(frame: DataFrame, serial_port, log_service=None) -> int:
    """将网络数据帧的载荷写入串口，返回写入的字节数。"""
    # 记录网络→串口方向的数据日志
    if log_service is not None:
        log_service.write_data("network_to_serial", frame.payload)
    return serial_port.write(frame.payload)


def bridge_serial_to_network(sock, serial_port, direction: str, log_service=None) -> int:
    """从串口读取数据并封装为网络数据帧发送到 socket。"""
    payload = serial_port.read(4096)
    if not payload:
        return 0
    # 记录串口→网络方向的数据日志
    if log_service is not None:
        log_service.write_data(direction, payload)
    send_frame(sock, DataFrame(direction=direction, payload=payload))
    return len(payload)
