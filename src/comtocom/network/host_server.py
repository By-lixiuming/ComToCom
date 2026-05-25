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
        """用 HostServiceConfig 初始化会话策略，维护当前连接状态。"""
        self.config = config
        self.active_connection = False

    def validate(self, request: HandshakeRequest) -> tuple[bool, str]:
        """验证握手请求：检查串口是否被占用以及参数是否匹配。"""
        settings = self.config.serial
        # 如果当前已有活跃连接，拒绝新请求
        if self.active_connection:
            return False, "串口已被占用"
        # 检查客户端提供的串口参数是否与服务端配置完全一致
        if (
            settings.baudrate != request.baudrate
            or settings.data_bits != request.data_bits
            or settings.parity != request.parity
            or settings.stop_bits != request.stop_bits
        ):
            return False, "串口参数不匹配"
        return True, ""
