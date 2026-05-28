from PyQt6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from comtocom.serial.scan import scan_serial_ports

BAUDRATE_OPTIONS = ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"]
DATA_BITS_OPTIONS = ["5", "6", "7", "8"]
PARITY_OPTIONS = ["None", "Even", "Odd"]
STOP_BITS_OPTIONS = ["1", "2"]


class HostWidget(QWidget):
    def __init__(self, controller=None) -> None:
        """初始化物理机模式面板，创建表单输入和启停控制按钮。"""
        super().__init__()
        self.controller = controller
        # 创建串口下拉选框和刷新按钮
        self.serial_port_combo = QComboBox(objectName="serial_port_combo")
        self.serial_port_combo.setEditable(True)
        self.refresh_ports_button = QPushButton("刷新")
        self.refresh_ports_button.clicked.connect(self._refresh_serial_ports)
        # 创建监听端口输入框
        self.listen_port_input = QLineEdit(objectName="listen_port_input")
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
        # 创建启动/停止按钮，初始仅显示启动按钮
        self.start_button = QPushButton("启动")
        self.stop_button = QPushButton("停止")
        self.stop_button.setVisible(False)
        self.status_label = QLabel("未启动")
        # 串口行：下拉框 + 刷新按钮
        serial_port_row = QHBoxLayout()
        serial_port_row.addWidget(self.serial_port_combo, stretch=1)
        serial_port_row.addWidget(self.refresh_ports_button)
        # 构建表单布局
        form = QFormLayout()
        form.addRow("真实串口", serial_port_row)
        form.addRow("监听端口", self.listen_port_input)
        form.addRow("波特率", self.baudrate_combo)
        form.addRow("数据位", self.data_bits_combo)
        form.addRow("校验位", self.parity_combo)
        form.addRow("停止位", self.stop_bits_combo)
        # 构建主垂直布局
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status_label)
        layout.addWidget(self.start_button)
        layout.addWidget(self.stop_button)
        # 绑定按钮点击事件
        self.start_button.clicked.connect(self._on_start)
        self.stop_button.clicked.connect(self._on_stop)
        # 如果有控制器，连接状态变更信号到状态标签
        if controller:
            controller.status_changed.connect(self.status_label.setText)
        # 初始扫描串口
        self._refresh_serial_ports()

    def _refresh_serial_ports(self) -> None:
        """扫描并刷新串口下拉列表。"""
        current = self.serial_port_combo.currentText()
        self.serial_port_combo.clear()
        ports = scan_serial_ports()
        for info in ports:
            self.serial_port_combo.addItem(info.device)
        # 恢复之前选中的串口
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
            self.start_button.setVisible(False)
            self.stop_button.setVisible(True)

    def _on_stop(self) -> None:
        """处理停止按钮点击事件，停止物理机监听。"""
        if self.controller:
            self.controller.stop()
            self.start_button.setVisible(True)
            self.stop_button.setVisible(False)
