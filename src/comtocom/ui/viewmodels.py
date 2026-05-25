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
    """物理机模式表单状态，记录串口和监听端口的输入值。"""
    serial_port: str = ""
    listen_port: str = "9000"


@dataclass(slots=True)
class ClientFormState:
    """服务机模式表单状态，记录目标主机、端口、虚拟串口等输入值。"""
    host: str = ""
    port: str = "9000"
    virtual_port_name: str = ""
    enable_data_log: bool = False


class AppContext:
    def __init__(self, config_dir: Path) -> None:
        """初始化应用上下文，加载 JSON 配置存储。"""
        self.store = JsonConfigStore(config_dir / "config.json")


class HostController(QObject):
    """物理机端控制器，管理监听服务的启动和停止。"""
    status_changed = pyqtSignal(str)

    def __init__(self) -> None:
        """初始化物理机端控制器，设置运行时和运行状态。"""
        super().__init__()
        self.runtime: HostRuntime | None = None
        self._running = False

    def start(self, serial_port: str, listen_port: int) -> None:
        """启动物理机监听服务并建立 TCP 监听端口。"""
        # 如果已在运行中则跳过重复启动
        if self._running:
            return
        # 构造主机服务配置并创建运行时
        config = HostServiceConfig(
            name="物理机",
            serial_port=serial_port,
            listen_port=listen_port,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        )
        self.runtime = HostRuntime(config, serial_factory=RealSerialPort.from_host_config)
        # 启动 TCP 监听
        self.runtime.start_listening()
        self._running = True
        self.status_changed.emit(f"监听中 端口 {self.runtime.listening_port}")

    def stop(self) -> None:
        """停止物理机监听服务并释放资源。"""
        # 如果未在运行则无需操作
        if not self._running or self.runtime is None:
            return
        self.runtime.stop()
        self._running = False
        self.status_changed.emit("未启动")


class ClientController(QObject):
    """服务机端控制器，管理与远程主机的 TCP 连接。"""
    status_changed = pyqtSignal(str)

    def __init__(self) -> None:
        """初始化服务机端控制器，设置运行时。"""
        super().__init__()
        self.runtime: ClientRuntime | None = None

    def connect_to_host(
        self, host: str, port: int, virtual_port_name: str
    ) -> None:
        """发起与服务机的 TCP 连接握手，在后台线程中执行。"""
        # 构造客户端连接配置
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

        # 在后台线程中执行连接握手，避免阻塞 UI
        def _connect() -> None:
            success = self.runtime.tcp_connect_and_handshake()
            # 根据连接结果更新状态显示
            if success:
                self.status_changed.emit(f"已连接 {virtual_port_name or 'auto'}")
            else:
                self.status_changed.emit(f"连接失败 {self.runtime.state.last_error}")

        threading.Thread(target=_connect, daemon=True).start()
