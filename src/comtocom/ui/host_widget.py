from PyQt6.QtWidgets import QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class HostWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.serial_port_input = QLineEdit(objectName="serial_port_input")
        self.listen_port_input = QLineEdit(objectName="listen_port_input")
        self.start_button = QPushButton("启动")
        self.status_label = QLabel("未启动")
        form = QFormLayout()
        form.addRow("真实串口", self.serial_port_input)
        form.addRow("监听端口", self.listen_port_input)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status_label)
        layout.addWidget(self.start_button)
