from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from comtocom.domain.models import AppConfig, ClientConnectionConfig, HostServiceConfig, SerialSettings


class JsonConfigStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load_all(self) -> AppConfig:
        if not self.path.exists():
            return AppConfig()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return AppConfig(
            host_configs=[self._host_from_dict(item) for item in payload.get("host_configs", [])],
            client_configs=[self._client_from_dict(item) for item in payload.get("client_configs", [])],
        )

    def save_client_config(self, config: ClientConnectionConfig) -> None:
        data = self.load_all()
        data.client_configs.append(config)
        self._write(data)

    def save_host_config(self, config: HostServiceConfig) -> None:
        data = self.load_all()
        data.host_configs.append(config)
        self._write(data)

    def _write(self, data: AppConfig) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(asdict(data), ensure_ascii=False, indent=2), encoding="utf-8")

    def _client_from_dict(self, payload: dict) -> ClientConnectionConfig:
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
        return HostServiceConfig(
            name=payload["name"],
            serial_port=payload["serial_port"],
            listen_port=payload["listen_port"],
            serial=SerialSettings(**payload["serial"]),
            log_data=payload.get("log_data", False),
            data_log_dir=payload.get("data_log_dir", ""),
        )
