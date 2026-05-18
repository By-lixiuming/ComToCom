from __future__ import annotations

import serial

from comtocom.domain.models import HostServiceConfig, SerialSettings


class RealSerialPort:
    def __init__(self, port: str, settings: SerialSettings) -> None:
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
        return cls(port=config.serial_port, settings=config.serial)

    def read(self, size: int = 4096) -> bytes:
        return self._serial.read(size)

    def write(self, payload: bytes) -> int:
        return self._serial.write(payload)

    def close(self) -> None:
        self._serial.close()
