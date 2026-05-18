from PyQt6.QtWidgets import QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class HostWidget(QWidget):
    def __init__(self, controller=None) -> None:
        super().__init__()
        self.controller = controller
        self.serial_port_input = QLineEdit(objectName="serial_port_input")
        self.listen_port_input = QLineEdit(objectName="listen_port_input")
        self.start_button = QPushButton("启动")
        self.stop_button = QPushButton("停止")
        self.stop_button.setVisible(False)
        self.status_label = QLabel("未启动")
        form = QFormLayout()
        form.addRow("真实串口", self.serial_port_input)
        form.addRow("监听端口", self.listen_port_input)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status_label)
        layout.addWidget(self.start_button)
        layout.addWidget(self.stop_button)
        self.start_button.clicked.connect(self._on_start)
        self.stop_button.clicked.connect(self._on_stop)
        if controller:
            controller.status_changed.connect(self.status_label.setText)

    def _on_start(self) -> None:
        if self.controller:
            port = int(self.listen_port_input.text() or "0")
            self.controller.start(self.serial_port_input.text(), port)
            self.start_button.setVisible(False)
            self.stop_button.setVisible(True)

    def _on_stop(self) -> None:
        if self.controller:
            self.controller.stop()
            self.start_button.setVisible(True)
            self.stop_button.setVisible(False)
