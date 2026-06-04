from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from comtocom.domain.models import AppConfig, ClientConnectionConfig, HostServiceConfig, SerialSettings


class JsonConfigStore:
    """基于 JSON 文件的配置持久化存取类，保存最后一次使用的配置。"""

    def __init__(self, path: Path) -> None:
        """初始化配置存储，指定配置文件路径。"""
        self.path = path

    def load_all(self) -> AppConfig:
        """加载全部配置，若文件不存在或格式不兼容则返回默认配置。"""
        if not self.path.exists():
            return AppConfig()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        last_host = payload.get("last_host_config")
        last_client = payload.get("last_client_config")
        return AppConfig(
            last_host_config=self._host_from_dict(last_host) if last_host else None,
            last_client_config=self._client_from_dict(last_client) if last_client else None,
        )

    def load_last_host_config(self) -> HostServiceConfig | None:
        """加载最后一次使用的主机配置。"""
        return self.load_all().last_host_config

    def load_last_client_config(self) -> ClientConnectionConfig | None:
        """加载最后一次使用的客户端配置。"""
        return self.load_all().last_client_config

    def save_client_config(self, config: ClientConnectionConfig) -> None:
        """保存客户端连接配置，覆盖最后一次值。"""
        data = self.load_all()
        data.last_client_config = config
        self._write(data)

    def save_host_config(self, config: HostServiceConfig) -> None:
        """保存服务端监听配置，覆盖最后一次值。"""
        data = self.load_all()
        data.last_host_config = config
        self._write(data)

    def _write(self, data: AppConfig) -> None:
        """将完整配置写入 JSON 文件，自动创建父目录。"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(asdict(data), ensure_ascii=False, indent=2), encoding="utf-8")

    def _client_from_dict(self, payload: dict) -> ClientConnectionConfig:
        """从字典反序列化为客户端连接配置对象。"""
        return ClientConnectionConfig(
            name=payload["name"],
            host=payload["host"],
            port=payload["port"],
            serial=SerialSettings(**payload["serial"]),
            input_port_name=payload.get("input_port_name", ""),
            virtual_port_name=payload["virtual_port_name"],
            log_data=payload.get("log_data", False),
            data_log_dir=payload.get("data_log_dir", ""),
        )

    def _host_from_dict(self, payload: dict) -> HostServiceConfig:
        """从字典反序列化为服务端监听配置对象。"""
        return HostServiceConfig(
            name=payload["name"],
            serial_port=payload["serial_port"],
            listen_port=payload["listen_port"],
            serial=SerialSettings(**payload["serial"]),
            log_data=payload.get("log_data", False),
            data_log_dir=payload.get("data_log_dir", ""),
        )
