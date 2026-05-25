from __future__ import annotations

from dataclasses import dataclass

from comtocom.domain.models import SerialSettings


@dataclass(slots=True, frozen=True)
class HandshakePayload:
    baudrate: int
    data_bits: int
    parity: str
    stop_bits: int


def build_handshake_payload(settings: SerialSettings) -> HandshakePayload:
    """从 SerialSettings 构造握手载荷，包含串口通信所需的全部参数。"""
    return HandshakePayload(
        baudrate=settings.baudrate,
        data_bits=settings.data_bits,
        parity=settings.parity,
        stop_bits=settings.stop_bits,
    )


@dataclass(slots=True, frozen=True)
class ClientSessionState:
    status: str
    virtual_port_name: str
    last_error: str = ""

    def connected(self, virtual_port_name: str) -> "ClientSessionState":
        """创建已连接状态的会话快照。"""
        return ClientSessionState(status="connected", virtual_port_name=virtual_port_name)

    def failed(self, message: str) -> "ClientSessionState":
        """创建失败状态的会话快照，携带错误信息用于上层处理。"""
        return ClientSessionState(status="error", virtual_port_name=self.virtual_port_name, last_error=message)
