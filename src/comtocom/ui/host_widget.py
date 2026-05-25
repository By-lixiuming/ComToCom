from PyQt6.QtWidgets import QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class HostWidget(QWidget):
    def __init__(self, controller=None) -> None:
        """初始化物理机模式面板，创建表单输入和启停控制按钮。"""
        super().__init__()
        self.controller = controller
        # 创建串口和端口输入框
        self.serial_port_input = QLineEdit(objectName="serial_port_input")
        self.listen_port_input = QLineEdit(objectName="listen_port_input")
        # 创建启动/停止按钮，初始仅显示启动按钮
        self.start_button = QPushButton("启动")
        self.stop_button = QPushButton("停止")
        self.stop_button.setVisible(False)
        self.status_label = QLabel("未启动")
        # 构建表单布局
        form = QFormLayout()
        form.addRow("真实串口", self.serial_port_input)
        form.addRow("监听端口", self.listen_port_input)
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

    def _on_start(self) -> None:
        """处理启动按钮点击事件，启动物理机监听。"""
        # 确认控制器存在后再启动
        if self.controller:
            port = int(self.listen_port_input.text() or "0")
            self.controller.start(self.serial_port_input.text(), port)
            # 启动成功后切换按钮显隐状态
            self.start_button.setVisible(False)
            self.stop_button.setVisible(True)

    def _on_stop(self) -> None:
        """处理停止按钮点击事件，停止物理机监听。"""
        # 确认控制器存在后再停止
        if self.controller:
            self.controller.stop()
            # 停止后切回启动按钮
            self.start_button.setVisible(True)
            self.stop_button.setVisible(False)
