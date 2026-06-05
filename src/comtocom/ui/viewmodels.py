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
    serial_data = pyqtSignal(bytes, str)
    network_data = pyqtSignal(bytes, str)
    error_occurred = pyqtSignal(str)

    def __init__(self, context: AppContext | None = None) -> None:
        """初始化物理机端控制器，设置运行时和运行状态。"""
        super().__init__()
        self._context = context
        self.runtime: HostRuntime | None = None
        self._running = False

    def load_last_config(self) -> dict | None:
        """从配置存储加载最后一次使用的主机配置。"""
        if self._context is None:
            return None
        config = self._context.store.load_last_host_config()
        if config is None:
            return None
        return {
            "serial_port": config.serial_port,
            "listen_port": str(config.listen_port),
            "baudrate": config.serial.baudrate,
            "data_bits": config.serial.data_bits,
            "parity": config.serial.parity,
            "stop_bits": config.serial.stop_bits,
        }

    def start(
        self,
        serial_port: str,
        listen_port: int,
        *,
        baudrate: int = 115200,
        data_bits: int = 8,
        parity: str = "N",
        stop_bits: int = 1,
    ) -> None:
        """启动物理机监听服务并建立 TCP 监听端口。"""
        if self._running:
            self.stop()
        config = HostServiceConfig(
            name="物理机",
            serial_port=serial_port,
            listen_port=listen_port,
            serial=SerialSettings(baudrate=baudrate, data_bits=data_bits, parity=parity, stop_bits=stop_bits),
        )
        if self._context is not None:
            self._context.store.save_host_config(config)
        self.runtime = HostRuntime(config, serial_factory=RealSerialPort.from_host_config,
                                   on_serial_data=self.serial_data.emit, on_network_data=self.network_data.emit)
        try:
            self.runtime.start_listening()
        except Exception as exc:
            self.runtime.stop()
            self.runtime = None
            self.error_occurred.emit(f"启动失败：{exc}")
            return
        self._running = True
        self.status_changed.emit(f"监听中 端口 {self.runtime.listening_port}")

    def send_to_serial(self, data: bytes) -> None:
        """手动向真实串口写入数据。"""
        if self.runtime:
            self.runtime.send_to_serial(data)

    def send_to_network(self, data: bytes) -> None:
        """手动通过 TCP 发送数据给对端。"""
        if self.runtime:
            self.runtime.send_to_network(data)

    def stop(self) -> None:
        """停止物理机监听服务并释放资源。"""
        if not self._running or self.runtime is None:
            return
        self.runtime.stop()
        self._running = False
        self.status_changed.emit("未启动")


class ClientController(QObject):
    """服务机端控制器，管理与远程主机的 TCP 连接。"""
    status_changed = pyqtSignal(str)
    serial_data = pyqtSignal(bytes, str)
    network_data = pyqtSignal(bytes, str)
    error_occurred = pyqtSignal(str)

    def __init__(self, context: AppContext | None = None) -> None:
        """初始化服务机端控制器，设置运行时。"""
        super().__init__()
        self._context = context
        self.runtime: ClientRuntime | None = None

    def load_last_config(self) -> dict | None:
        """从配置存储加载最后一次使用的客户端配置。"""
        if self._context is None:
            return None
        config = self._context.store.load_last_client_config()
        if config is None:
            return None
        return {
            "host": config.host,
            "port": str(config.port),
            "input_port_name": config.input_port_name,
            "virtual_port_name": config.virtual_port_name,
            "baudrate": config.serial.baudrate,
            "data_bits": config.serial.data_bits,
            "parity": config.serial.parity,
            "stop_bits": config.serial.stop_bits,
            "enable_data_log": config.log_data,
        }

    def connect_to_host(
        self,
        host: str,
        port: int,
        input_port_name: str,
        virtual_port_name: str,
        *,
        baudrate: int = 115200,
        data_bits: int = 8,
        parity: str = "N",
        stop_bits: int = 1,
        enable_data_log: bool = False,
    ) -> None:
        """发起与服务机的 TCP 连接握手，在后台线程中执行。"""
        config = ClientConnectionConfig(
            name="服务机",
            host=host,
            port=port,
            serial=SerialSettings(baudrate=baudrate, data_bits=data_bits, parity=parity, stop_bits=stop_bits),
            input_port_name=input_port_name,
            virtual_port_name=virtual_port_name,
            log_data=enable_data_log,
            data_log_dir="",
        )
        if self._context is not None:
            self._context.store.save_client_config(config)
        self.runtime = ClientRuntime(config, on_serial_data=self.serial_data.emit, on_network_data=self.network_data.emit)
        self.status_changed.emit("连接中...")

        def _connect() -> None:
            try:
                success = self.runtime.tcp_connect_and_handshake()
            except Exception as exc:
                self.error_occurred.emit(f"连接失败：{exc}")
                self.status_changed.emit("连接失败")
                return
            if success:
                actual_port = self.runtime.state.virtual_port_name
                self.status_changed.emit(f"已连接 {actual_port}")
            else:
                self.status_changed.emit(f"连接失败 {self.runtime.state.last_error}")

        threading.Thread(target=_connect, daemon=True).start()

    def disconnect(self) -> None:
        """断开与远程主机的连接。"""
        if self.runtime is not None:
            self.runtime.close_session()
            self.runtime = None
            self.status_changed.emit("已断开")

    def send_to_virtual_serial(self, data: bytes) -> None:
        """手动向虚拟串口写入数据。"""
        if self.runtime:
            self.runtime.send_to_virtual_serial(data)
