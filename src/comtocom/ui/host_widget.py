from PyQt6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from comtocom.serial.scan import scan_serial_ports
from comtocom.ui.collapsible_box import CollapsibleBox
from comtocom.ui.debug_panel import DebugPanel

BAUDRATE_OPTIONS = ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"]
DATA_BITS_OPTIONS = ["5", "6", "7", "8"]
PARITY_OPTIONS = ["None", "Even", "Odd"]
STOP_BITS_OPTIONS = ["1", "2"]


class HostWidget(QWidget):
    def __init__(self, controller=None) -> None:
        """初始化物理机模式面板，创建表单输入和启停控制按钮。"""
        super().__init__()
        self.controller = controller
        # ── 区域一：物理机设置 ──
        self.serial_port_combo = QComboBox(objectName="serial_port_combo")
        self.serial_port_combo.setEditable(True)
        self.refresh_ports_button = QPushButton("刷新")
        self.refresh_ports_button.clicked.connect(self._refresh_serial_ports)
        self.listen_port_input = QLineEdit(objectName="listen_port_input")
        self.baudrate_combo = QComboBox(objectName="baudrate_combo")
        self.baudrate_combo.addItems(BAUDRATE_OPTIONS)
        self.baudrate_combo.setCurrentText("115200")
        self.data_bits_combo = QComboBox(objectName="data_bits_combo")
        self.data_bits_combo.addItems(DATA_BITS_OPTIONS)
        self.data_bits_combo.setCurrentText("8")
        self.parity_combo = QComboBox(objectName="parity_combo")
        self.parity_combo.addItems(PARITY_OPTIONS)
        self.stop_bits_combo = QComboBox(objectName="stop_bits_combo")
        self.stop_bits_combo.addItems(STOP_BITS_OPTIONS)
        self.start_button = QPushButton("启动")
        self.stop_button = QPushButton("停止")
        self.stop_button.setVisible(False)
        self.status_label = QLabel("未启动")
        serial_port_row = QHBoxLayout()
        serial_port_row.addWidget(self.serial_port_combo, stretch=1)
        serial_port_row.addWidget(self.refresh_ports_button)
        form = QFormLayout()
        form.addRow("真实串口", serial_port_row)
        form.addRow("监听端口", self.listen_port_input)
        form.addRow("波特率", self.baudrate_combo)
        form.addRow("数据位", self.data_bits_combo)
        form.addRow("校验位", self.parity_combo)
        form.addRow("停止位", self.stop_bits_combo)
        self.settings_box = CollapsibleBox("物理机设置")
        sl = self.settings_box.content_layout()
        sl.addLayout(form)
        sl.addWidget(self.status_label)
        sl.addWidget(self.start_button)
        sl.addWidget(self.stop_button)
        # ── 区域二：串口收发 ──
        self.serial_debug_panel = DebugPanel(send_labels=["发到串口"])
        self.serial_debug_panel.send_buttons[0].clicked.connect(self._on_send_serial)
        self.serial_debug_box = CollapsibleBox("串口收发")
        self.serial_debug_box.content_layout().addWidget(self.serial_debug_panel)
        # ── 区域三：与服务机通信 ──
        self.network_debug_panel = DebugPanel(send_labels=["发到网络"])
        self.network_debug_panel.send_buttons[0].clicked.connect(self._on_send_network)
        self.network_debug_box = CollapsibleBox("与服务机通信")
        self.network_debug_box.content_layout().addWidget(self.network_debug_panel)
        # ── 主布局 ──
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.settings_box)
        layout.addWidget(self.serial_debug_box)
        layout.addWidget(self.network_debug_box)
        # 绑定事件
        self.start_button.clicked.connect(self._on_start)
        self.stop_button.clicked.connect(self._on_stop)
        if controller:
            controller.status_changed.connect(self.status_label.setText)
            controller.serial_data.connect(self.serial_debug_panel.append_data)
            controller.network_data.connect(self.network_debug_panel.append_data)
            controller.error_occurred.connect(self._show_error)
        self._refresh_serial_ports()

    def _show_error(self, message: str) -> None:
        """弹出错误提示框。"""
        QMessageBox.critical(self, "错误", message)

    def _refresh_serial_ports(self) -> None:
        """扫描并刷新串口下拉列表。"""
        current = self.serial_port_combo.currentText()
        self.serial_port_combo.clear()
        ports = scan_serial_ports()
        for info in ports:
            self.serial_port_combo.addItem(info.device)
        if current:
            index = self.serial_port_combo.findText(current)
            if index >= 0:
                self.serial_port_combo.setCurrentIndex(index)
            else:
                self.serial_port_combo.setEditText(current)

    def get_serial_settings(self) -> dict:
        """获取当前串口参数下拉框的值。"""
        return {
            "baudrate": int(self.baudrate_combo.currentText()),
            "data_bits": int(self.data_bits_combo.currentText()),
            "parity": {"None": "N", "Even": "E", "Odd": "O"}[self.parity_combo.currentText()],
            "stop_bits": int(self.stop_bits_combo.currentText()),
        }

    def _on_start(self) -> None:
        """处理启动按钮点击事件，启动物理机监听。"""
        if self.controller:
            port = int(self.listen_port_input.text() or "0")
            serial_params = self.get_serial_settings()
            self.controller.start(
                self.serial_port_combo.currentText(),
                port,
                baudrate=serial_params["baudrate"],
                data_bits=serial_params["data_bits"],
                parity=serial_params["parity"],
                stop_bits=serial_params["stop_bits"],
            )
            # 启动成功才切换按钮状态，失败时 error_occurred 弹窗提示
            if self.controller._running:
                self.start_button.setVisible(False)
                self.stop_button.setVisible(True)

    def _on_stop(self) -> None:
        """处理停止按钮点击事件，停止物理机监听。"""
        if self.controller:
            self.controller.stop()
            self.start_button.setVisible(True)
            self.stop_button.setVisible(False)

    def _on_send_serial(self) -> None:
        """处理发到串口按钮点击事件。"""
        if self.controller:
            data = self.serial_debug_panel.get_send_bytes()
            if data:
                self.controller.send_to_serial(data)

    def _on_send_network(self) -> None:
        """处理发到网络按钮点击事件。"""
        if self.controller:
            data = self.network_debug_panel.get_send_bytes()
            if data:
                self.controller.send_to_network(data)
