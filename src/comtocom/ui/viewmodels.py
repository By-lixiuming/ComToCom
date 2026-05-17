from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from comtocom.config.store import JsonConfigStore


@dataclass(slots=True)
class HostFormState:
    serial_port: str = ""
    listen_port: str = "9000"


@dataclass(slots=True)
class ClientFormState:
    host: str = ""
    port: str = "9000"
    virtual_port_name: str = ""
    enable_data_log: bool = False


class AppContext:
    def __init__(self, config_dir: Path) -> None:
        self.store = JsonConfigStore(config_dir / "config.json")
