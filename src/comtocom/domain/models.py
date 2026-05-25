from __future__ import annotations

from dataclasses import field, dataclass


@dataclass(slots=True)
class SerialSettings:
    """串口参数设置：波特率、数据位、校验位、停止位。"""
    baudrate: int
    data_bits: int
    parity: str
    stop_bits: int


@dataclass(slots=True)
class ClientConnectionConfig:
    """客户端连接配置：目标主机、端口、串口参数及虚拟串口选项。"""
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
    """服务端监听配置：本地串口、监听端口及串口参数。"""
    name: str
    serial_port: str
    listen_port: int
    serial: SerialSettings
    log_data: bool = False
    data_log_dir: str = ""


@dataclass(slots=True)
class AppConfig:
    """应用完整配置：包含服务端与客户端的所有配置项。"""
    host_configs: list[HostServiceConfig] = field(default_factory=list)
    client_configs: list[ClientConnectionConfig] = field(default_factory=list)
