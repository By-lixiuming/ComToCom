from __future__ import annotations

from dataclasses import field, dataclass


@dataclass(slots=True)
class SerialSettings:
    baudrate: int
    data_bits: int
    parity: str
    stop_bits: int


@dataclass(slots=True)
class ClientConnectionConfig:
    name: str
    host: str
    port: int
    serial: SerialSettings
    virtual_port_name: str
    auto_assign_virtual_port: bool
    log_data: bool
    data_log_dir: str


@dataclass(slots=True)
class HostServiceConfig:
    name: str
    serial_port: str
    listen_port: int
    serial: SerialSettings
    log_data: bool = False
    data_log_dir: str = ""


@dataclass(slots=True)
class AppConfig:
    host_configs: list[HostServiceConfig] = field(default_factory=list)
    client_configs: list[ClientConnectionConfig] = field(default_factory=list)
