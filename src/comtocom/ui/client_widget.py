from PyQt6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

BAUDRATE_OPTIONS = ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"]
DATA_BITS_OPTIONS = ["5", "6", "7", "8"]
PARITY_OPTIONS = ["None", "Even", "Odd"]
STOP_BITS_OPTIONS = ["1", "2"]


class ClientWidget(QWidget):
    def __init__(self, controller=None) -> None:
        """初始化服务机模式面板，创建连接表单和数据记录选项。"""
        super().__init__()
        self.controller = controller
        # 创建目标主机、端口和虚拟串口输入框
        self.host_input = QLineEdit(objectName="host_input")
        self.port_input = QLineEdit(objectName="port_input")
        self.virtual_port_input = QLineEdit(objectName="virtual_port_input")
        # 创建串口参数下拉框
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
        # 创建数据记录选项、连接和断开按钮
        self.data_log_checkbox = QCheckBox("记录收发数据", objectName="data_log_checkbox")
        self.connect_button = QPushButton("连接")
        self.disconnect_button = QPushButton("断开")
        self.disconnect_button.setVisible(False)
        self.status_label = QLabel("未连接")
        # 构建表单布局
        form = QFormLayout()
        form.addRow("目标 IP", self.host_input)
        form.addRow("目标端口", self.port_input)
        form.addRow("虚拟串口名", self.virtual_port_input)
        form.addRow("波特率", self.baudrate_combo)
        form.addRow("数据位", self.data_bits_combo)
        form.addRow("校验位", self.parity_combo)
        form.addRow("停止位", self.stop_bits_combo)
        # 构建主垂直布局
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status_label)
        layout.addWidget(self.data_log_checkbox)
        layout.addWidget(self.connect_button)
        layout.addWidget(self.disconnect_button)
        # 绑定按钮点击事件
        self.connect_button.clicked.connect(self._on_connect)
        self.disconnect_button.clicked.connect(self._on_disconnect)
        # 如果有控制器，连接状态变更信号到状态标签
        if controller:
            controller.status_changed.connect(self._on_status_changed)

    def get_serial_settings(self) -> dict:
        """获取当前串口参数下拉框的值。"""
        return {
            "baudrate": int(self.baudrate_combo.currentText()),
            "data_bits": int(self.data_bits_combo.currentText()),
            "parity": {"None": "N", "Even": "E", "Odd": "O"}[self.parity_combo.currentText()],
            "stop_bits": int(self.stop_bits_combo.currentText()),
        }

    def _on_connect(self) -> None:
        """处理连接按钮点击事件，发起与服务机的 TCP 连接。"""
        if self.controller:
            port = int(self.port_input.text() or "9000")
            serial_params = self.get_serial_settings()
            self.controller.connect_to_host(
                self.host_input.text(),
                port,
                self.virtual_port_input.text(),
                baudrate=serial_params["baudrate"],
                data_bits=serial_params["data_bits"],
                parity=serial_params["parity"],
                stop_bits=serial_params["stop_bits"],
                enable_data_log=self.data_log_checkbox.isChecked(),
            )
            self.connect_button.setVisible(False)
            self.disconnect_button.setVisible(True)

    def _on_disconnect(self) -> None:
        """处理断开按钮点击事件。"""
        if self.controller:
            self.controller.disconnect()
            self.connect_button.setVisible(True)
            self.disconnect_button.setVisible(False)

    def _on_status_changed(self, text: str) -> None:
        """处理状态变更信号，更新状态标签。"""
        self.status_label.setText(text)
        # 连接失败或断开时，恢复按钮状态
        if "失败" in text or "断开" in text:
            self.connect_button.setVisible(True)
            self.disconnect_button.setVisible(False)
