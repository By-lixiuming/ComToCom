from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from comtocom.domain.models import AppConfig, ClientConnectionConfig, HostServiceConfig, SerialSettings


class JsonConfigStore:
    """基于 JSON 文件的配置持久化存取类。"""

    def __init__(self, path: Path) -> None:
        """初始化配置存储，指定配置文件路径。"""
        self.path = path

    def load_all(self) -> AppConfig:
        """加载全部配置，若文件不存在则返回默认配置。"""
        # 若配置文件不存在，直接返回空默认配置
        if not self.path.exists():
            return AppConfig()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return AppConfig(
            host_configs=[self._host_from_dict(item) for item in payload.get("host_configs", [])],
            client_configs=[self._client_from_dict(item) for item in payload.get("client_configs", [])],
        )

    def save_client_config(self, config: ClientConnectionConfig) -> None:
        """保存客户端连接配置，追加到现有配置列表中。"""
        data = self.load_all()
        data.client_configs.append(config)
        self._write(data)

    def save_host_config(self, config: HostServiceConfig) -> None:
        """保存服务端监听配置，追加到现有配置列表中。"""
        data = self.load_all()
        data.host_configs.append(config)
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
            virtual_port_name=payload["virtual_port_name"],
            auto_assign_virtual_port=payload["auto_assign_virtual_port"],
            log_data=payload["log_data"],
            data_log_dir=payload["data_log_dir"],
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
