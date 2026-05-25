from __future__ import annotations

import serial

from comtocom.domain.models import HostServiceConfig, SerialSettings


class RealSerialPort:
    """真实串口封装，提供读写与关闭操作。"""

    def __init__(self, port: str, settings: SerialSettings) -> None:
        """打开指定串口，应用串口参数配置。"""
        self._serial = serial.Serial(
            port=port,
            baudrate=settings.baudrate,
            bytesize=settings.data_bits,
            parity=settings.parity,
            stopbits=settings.stop_bits,
            timeout=0,
        )

    @classmethod
    def from_host_config(cls, config: HostServiceConfig) -> "RealSerialPort":
        """根据 HostServiceConfig 创建真实串口实例。"""
        return cls(port=config.serial_port, settings=config.serial)

    def read(self, size: int = 4096) -> bytes:
        """从串口读取最多 size 字节的数据。"""
        return self._serial.read(size)

    def write(self, payload: bytes) -> int:
        """向串口写入数据，返回实际写入的字节数。"""
        return self._serial.write(payload)

    def close(self) -> None:
        """关闭串口连接。"""
        self._serial.close()
