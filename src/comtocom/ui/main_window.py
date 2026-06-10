from __future__ import annotations
import pathlib

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QComboBox, QMainWindow, QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from comtocom.ui.collapsible_box import CollapsibleBox

from comtocom.ui.client_widget import ClientWidget
from comtocom.ui.host_widget import HostWidget
from comtocom.ui.log_viewer import LogViewerWidget
from comtocom.ui.viewmodels import AppContext, ClientController, HostController


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext | None = None) -> None:
        """初始化主窗口，设置模式选择、控制器和 UI 布局。"""
        super().__init__()
        self.context = context
        self._tray_controller = None
        self.setWindowTitle("ComToCom")
        self.setWindowIcon(QIcon(str(pathlib.Path(__file__).resolve().parent / "comtocom.ico")))
        # 内容区域：模式选择 + 面板 + 日志
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(["物理机模式", "服务机模式"])

        self.host_controller = HostController(context=self.context)
        self.client_controller = ClientController(context=self.context)

        self.stack = QStackedWidget()
        self.stack.addWidget(HostWidget(controller=self.host_controller))
        self.stack.addWidget(ClientWidget(controller=self.client_controller))

        self.log_viewer = LogViewerWidget()
        if self.context is not None:
            log_path = self.context.store.path.parent / "logs" / "runtime.log"
            self.log_viewer.set_log_path(log_path)
        self.log_box = CollapsibleBox("运行日志")
        self.log_box.content_layout().addWidget(self.log_viewer)

        # 内容面板
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 8, 8, 8)
        content_layout.setSpacing(6)
        content_layout.addWidget(self.mode_selector)
        content_layout.addWidget(self.stack)
        content_layout.addWidget(self.log_box)

        # 用 QScrollArea 包裹内容：窗口小时出滚动条，折叠后窗口可收缩
        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setCentralWidget(scroll)

        # 允许窗口缩小到内容所需的最小尺寸（折叠后关键）
        self.setMinimumSize(420, 0)
        self.resize(580, 650)

        self.mode_selector.currentIndexChanged.connect(self.stack.setCurrentIndex)
        self.mode_selector.currentIndexChanged.connect(self._on_mode_changed)

        self.host_controller.status_changed.connect(self._on_host_status_changed)
        self.client_controller.status_changed.connect(self._on_client_status_changed)

        self._populate_from_config()

    def _populate_from_config(self) -> None:
        """从配置存储回填表单字段。"""
        host_config = self.host_controller.load_last_config()
        if host_config:
            host_widget = self.stack.widget(0)
            host_widget.serial_port_combo.setCurrentText(host_config["serial_port"])
            host_widget.listen_port_input.setText(host_config["listen_port"])
            host_widget.baudrate_combo.setCurrentText(str(host_config["baudrate"]))
            host_widget.data_bits_combo.setCurrentText(str(host_config["data_bits"]))
            parity_map = {"N": "None", "E": "Even", "O": "Odd"}
            host_widget.parity_combo.setCurrentText(parity_map.get(host_config["parity"], "None"))
            host_widget.stop_bits_combo.setCurrentText(str(host_config["stop_bits"]))

        client_config = self.client_controller.load_last_config()
        if client_config:
            client_widget = self.stack.widget(1)
            client_widget.host_input.setText(client_config["host"])
            client_widget.port_input.setText(client_config["port"])
            client_widget.input_port_combo.setCurrentText(client_config.get("input_port_name", ""))
            client_widget.forward_port_combo.setCurrentText(client_config["virtual_port_name"])
            client_widget.baudrate_combo.setCurrentText(str(client_config["baudrate"]))
            client_widget.data_bits_combo.setCurrentText(str(client_config["data_bits"]))
            parity_map = {"N": "None", "E": "Even", "O": "Odd"}
            client_widget.parity_combo.setCurrentText(parity_map.get(client_config["parity"], "None"))
            client_widget.stop_bits_combo.setCurrentText(str(client_config["stop_bits"]))
            client_widget.data_log_checkbox.setChecked(client_config["enable_data_log"])

    def closeEvent(self, event: QEvent) -> None:
        """关闭事件：若有托盘图标则最小化到托盘，否则正常退出。"""
        if self._tray_controller is not None:
            event.ignore()
            self.hide()
        else:
            event.accept()

    def _on_host_status_changed(self, status: str) -> None:
        """物理机状态变化时更新托盘图标状态。"""
        if self._tray_controller is not None and self.mode_selector.currentIndex() == 0:
            running = self.host_controller._running
            self._tray_controller.update_state(running, "物理机")

    def _on_client_status_changed(self, status: str) -> None:
        """服务机状态变化时更新托盘图标状态。"""
        if self._tray_controller is not None and self.mode_selector.currentIndex() == 1:
            running = self.client_controller.runtime is not None
            self._tray_controller.update_state(running, "服务机")

    def _on_mode_changed(self, index: int) -> None:
        """模式切换时同步更新托盘图标状态。"""
        if self._tray_controller is None:
            return
        if index == 0:
            running = self.host_controller._running
            self._tray_controller.update_state(running, "物理机")
        else:
            running = self.client_controller.runtime is not None
            self._tray_controller.update_state(running, "服务机")
