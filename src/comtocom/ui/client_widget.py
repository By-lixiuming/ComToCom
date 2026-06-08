from PyQt6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from comtocom.serial.scan import scan_serial_ports
from comtocom.ui.collapsible_box import CollapsibleBox
from comtocom.ui.debug_panel import DebugPanel

BAUDRATE_OPTIONS = ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"]
DATA_BITS_OPTIONS = ["5", "6", "7", "8"]
PARITY_OPTIONS = ["None", "Even", "Odd"]
STOP_BITS_OPTIONS = ["1", "2"]


class ClientWidget(QWidget):
    def __init__(self, controller=None) -> None:
        """初始化服务机模式面板，创建连接表单和数据记录选项。"""
        super().__init__()
        self.controller = controller
        self._serial_connected = False
        # ── 区域一：服务机设置 ──
        self.host_input = QLineEdit(objectName="host_input")
        self.port_input = QLineEdit(objectName="port_input")
        self.input_port_combo = QComboBox(objectName="input_port_combo")
        self.input_port_combo.setEditable(True)
        self.forward_port_combo = QComboBox(objectName="forward_port_combo")
        self.forward_port_combo.setEditable(True)
        self.refresh_ports_button = QPushButton("刷新")
        self.refresh_ports_button.clicked.connect(self._refresh_serial_ports)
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
        self.data_log_checkbox = QCheckBox("记录收发数据", objectName="data_log_checkbox")
        self.connect_button = QPushButton("连接")
        self.disconnect_button = QPushButton("断开")
        self.disconnect_button.setVisible(False)
        self.status_label = QLabel("未连接")
        input_port_row = QHBoxLayout()
        input_port_row.addWidget(self.input_port_combo, stretch=1)
        output_port_row = QHBoxLayout()
        output_port_row.addWidget(self.forward_port_combo, stretch=1)
        output_port_row.addWidget(self.refresh_ports_button)
        form = QFormLayout()
        form.addRow("目标 IP", self.host_input)
        form.addRow("目标端口", self.port_input)
        form.addRow("虚拟串口", input_port_row)
        form.addRow("转发串口", output_port_row)
        form.addRow("波特率", self.baudrate_combo)
        form.addRow("数据位", self.data_bits_combo)
        form.addRow("校验位", self.parity_combo)
        form.addRow("停止位", self.stop_bits_combo)
        self.settings_box = CollapsibleBox("服务机设置")
        sl = self.settings_box.content_layout()
        sl.addLayout(form)
        sl.addWidget(self.status_label)
        sl.addWidget(self.data_log_checkbox)
        sl.addWidget(self.connect_button)
        sl.addWidget(self.disconnect_button)
        # ── 区域二：收发调试 ──
        self.debug_panel = DebugPanel(send_labels=["发到虚拟串口"], show_connect=True)
        self.debug_panel.connect_clicked.connect(self._on_serial_connect)
        self.debug_panel.send_buttons[0].clicked.connect(self._on_send)
        self.debug_box = CollapsibleBox("收发调试")
        self.debug_box.content_layout().addWidget(self.debug_panel)
        # ── 主布局 ──
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.settings_box)
        layout.addWidget(self.debug_box)
        # 绑定事件
        self.connect_button.clicked.connect(self._on_tcp_connect)
        self.disconnect_button.clicked.connect(self._on_tcp_disconnect)
        if controller:
            controller.status_changed.connect(self._on_status_changed)
            controller.serial_data.connect(self.debug_panel.append_data)
            controller.network_data.connect(self.debug_panel.append_data)
            controller.error_occurred.connect(self._show_error)

    def _show_error(self, message: str) -> None:
        """弹出错误提示框。"""
        QMessageBox.critical(self, "错误", message)
        self._refresh_serial_ports()

    def _refresh_serial_ports(self) -> None:
        """扫描并刷新串口下拉列表。"""
        current_input = self.input_port_combo.currentText()
        current_output = self.forward_port_combo.currentText()
        ports = scan_serial_ports()
        for combo, current in [(self.input_port_combo, current_input), (self.forward_port_combo, current_output)]:
            combo.clear()
            for info in ports:
                combo.addItem(info.device)
            if current:
                index = combo.findText(current)
                if index >= 0:
                    combo.setCurrentIndex(index)
                else:
                    combo.setEditText(current)

    def get_serial_settings(self) -> dict:
        """获取当前串口参数下拉框的值。"""
        return {
            "baudrate": int(self.baudrate_combo.currentText()),
            "data_bits": int(self.data_bits_combo.currentText()),
            "parity": {"None": "N", "Even": "E", "Odd": "O"}[self.parity_combo.currentText()],
            "stop_bits": int(self.stop_bits_combo.currentText()),
        }

    def _on_tcp_connect(self) -> None:
        """处理 TCP 连接按钮点击事件。"""
        if self.controller:
            port = int(self.port_input.text() or "9000")
            serial_params = self.get_serial_settings()
            self.controller.connect_to_host(
                self.host_input.text(),
                port,
                self.input_port_combo.currentText(),
                self.forward_port_combo.currentText(),
                baudrate=serial_params["baudrate"],
                data_bits=serial_params["data_bits"],
                parity=serial_params["parity"],
                stop_bits=serial_params["stop_bits"],
                enable_data_log=self.data_log_checkbox.isChecked(),
            )
            self.connect_button.setVisible(False)
            self.disconnect_button.setVisible(True)

    def _on_tcp_disconnect(self) -> None:
        """处理 TCP 断开按钮点击事件。"""
        if self.controller:
            self.controller.disconnect()
            self.connect_button.setVisible(True)
            self.disconnect_button.setVisible(False)
            if self._serial_connected:
                self._serial_connected = False
                self.debug_panel.set_connected(False)

    def _on_serial_connect(self) -> None:
        """处理虚拟串口连接/断开按钮点击事件。"""
        if self._serial_connected:
            self._serial_connected = False
            self.debug_panel.set_connected(False)
        else:
            self._serial_connected = True
            self.debug_panel.set_connected(True)

    def _on_status_changed(self, text: str) -> None:
        """处理状态变更信号，更新状态标签。"""
        self.status_label.setText(text)
        if "失败" in text or "断开" in text:
            self.connect_button.setVisible(True)
            self.disconnect_button.setVisible(False)

    def _on_send(self) -> None:
        """处理发到虚拟串口按钮点击事件。"""
        if self.controller and self._serial_connected:
            data = self.debug_panel.get_send_bytes()
            if data:
                self.controller.send_to_virtual_serial(data)
