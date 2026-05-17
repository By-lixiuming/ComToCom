from __future__ import annotations

from dataclasses import dataclass

from comtocom.domain.models import HostServiceConfig


@dataclass(slots=True)
class HandshakeRequest:
    baudrate: int
    data_bits: int
    parity: str
    stop_bits: int


class HostSessionPolicy:
    def __init__(self, config: HostServiceConfig) -> None:
        self.config = config
        self.active_connection = False

    def validate(self, request: HandshakeRequest) -> tuple[bool, str]:
        settings = self.config.serial
        if self.active_connection:
            return False, "串口已被占用"
        if (
            settings.baudrate != request.baudrate
            or settings.data_bits != request.data_bits
            or settings.parity != request.parity
            or settings.stop_bits != request.stop_bits
        ):
            return False, "串口参数不匹配"
        return True, ""
