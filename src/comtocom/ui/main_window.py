from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QComboBox, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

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
        # 创建模式切换下拉框并填充选项
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(["物理机模式", "服务机模式"])

        # 创建物理机端和服务机端控制器
        self.host_controller = HostController(context=self.context)
        self.client_controller = ClientController(context=self.context)

        # 创建堆叠窗口部件，分别承载物理机模式和服务机模式的面板
        self.stack = QStackedWidget()
        self.stack.addWidget(HostWidget(controller=self.host_controller))
        self.stack.addWidget(ClientWidget(controller=self.client_controller))

        # 创建日志查看器（可折叠）
        self.log_viewer = LogViewerWidget()
        if self.context is not None:
            log_path = self.context.store.path.parent / "logs" / "runtime.log"
            self.log_viewer.set_log_path(log_path)
        self.log_box = CollapsibleBox("运行日志")
        self.log_box.content_layout().addWidget(self.log_viewer)

        # 构建主布局容器
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(self.mode_selector)
        layout.addWidget(self.stack)
        layout.addWidget(self.log_box)
        self.setCentralWidget(container)
        # 模式切换时自动切换对应的堆叠面板
        self.mode_selector.currentIndexChanged.connect(self.stack.setCurrentIndex)

        # 回填最后一次使用的配置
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
