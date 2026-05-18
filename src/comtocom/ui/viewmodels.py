from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from comtocom.config.store import JsonConfigStore
from comtocom.domain.models import ClientConnectionConfig, HostServiceConfig, SerialSettings
from comtocom.runtime.client_runtime import ClientRuntime
from comtocom.runtime.host_runtime import HostRuntime
from comtocom.serial.real_serial import RealSerialPort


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


class HostController(QObject):
    status_changed = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.runtime: HostRuntime | None = None
        self._running = False

    def start(self, serial_port: str, listen_port: int) -> None:
        if self._running:
            return
        config = HostServiceConfig(
            name="物理机",
            serial_port=serial_port,
            listen_port=listen_port,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        )
        self.runtime = HostRuntime(config, serial_factory=RealSerialPort.from_host_config)
        self.runtime.start_listening()
        self._running = True
        self.status_changed.emit(f"监听中 端口 {self.runtime.listening_port}")

    def stop(self) -> None:
        if not self._running or self.runtime is None:
            return
        self.runtime.stop()
        self._running = False
        self.status_changed.emit("未启动")


class ClientController(QObject):
    status_changed = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.runtime: ClientRuntime | None = None

    def connect_to_host(
        self, host: str, port: int, virtual_port_name: str
    ) -> None:
        config = ClientConnectionConfig(
            name="服务机",
            host=host,
            port=port,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
            virtual_port_name=virtual_port_name or "auto",
            auto_assign_virtual_port=not bool(virtual_port_name),
            log_data=False,
            data_log_dir="",
        )
        self.runtime = ClientRuntime(config)
        self.status_changed.emit("连接中...")

        def _connect() -> None:
            success = self.runtime.tcp_connect_and_handshake()
            if success:
                self.status_changed.emit(f"已连接 {virtual_port_name or 'auto'}")
            else:
                self.status_changed.emit(f"连接失败 {self.runtime.state.last_error}")

        threading.Thread(target=_connect, daemon=True).start()
