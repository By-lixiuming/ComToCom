from PyQt6.QtWidgets import QCheckBox, QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class ClientWidget(QWidget):
    def __init__(self, controller=None) -> None:
        """初始化服务机模式面板，创建连接表单和数据记录选项。"""
        super().__init__()
        self.controller = controller
        # 创建目标主机、端口和虚拟串口输入框
        self.host_input = QLineEdit(objectName="host_input")
        self.port_input = QLineEdit(objectName="port_input")
        self.virtual_port_input = QLineEdit(objectName="virtual_port_input")
        # 创建数据记录选项和连接按钮
        self.data_log_checkbox = QCheckBox("记录收发数据", objectName="data_log_checkbox")
        self.connect_button = QPushButton("连接")
        self.status_label = QLabel("未连接")
        # 构建表单布局
        form = QFormLayout()
        form.addRow("目标 IP", self.host_input)
        form.addRow("目标端口", self.port_input)
        form.addRow("虚拟串口名", self.virtual_port_input)
        # 构建主垂直布局
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status_label)
        layout.addWidget(self.data_log_checkbox)
        layout.addWidget(self.connect_button)
        # 绑定连接按钮点击事件
        self.connect_button.clicked.connect(self._on_connect)
        # 如果有控制器，连接状态变更信号到状态标签
        if controller:
            controller.status_changed.connect(self.status_label.setText)

    def _on_connect(self) -> None:
        """处理连接按钮点击事件，发起与服务机的 TCP 连接。"""
        # 确认控制器存在后再发起连接
        if self.controller:
            port = int(self.port_input.text() or "9000")
            self.controller.connect_to_host(
                self.host_input.text(),
                port,
                self.virtual_port_input.text(),
            )
