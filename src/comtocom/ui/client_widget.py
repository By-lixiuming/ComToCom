from PyQt6.QtWidgets import QCheckBox, QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class ClientWidget(QWidget):
    def __init__(self, controller=None) -> None:
        super().__init__()
        self.controller = controller
        self.host_input = QLineEdit(objectName="host_input")
        self.port_input = QLineEdit(objectName="port_input")
        self.virtual_port_input = QLineEdit(objectName="virtual_port_input")
        self.data_log_checkbox = QCheckBox("记录收发数据", objectName="data_log_checkbox")
        self.connect_button = QPushButton("连接")
        self.status_label = QLabel("未连接")
        form = QFormLayout()
        form.addRow("目标 IP", self.host_input)
        form.addRow("目标端口", self.port_input)
        form.addRow("虚拟串口名", self.virtual_port_input)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status_label)
        layout.addWidget(self.data_log_checkbox)
        layout.addWidget(self.connect_button)
        self.connect_button.clicked.connect(self._on_connect)
        if controller:
            controller.status_changed.connect(self.status_label.setText)

    def _on_connect(self) -> None:
        if self.controller:
            port = int(self.port_input.text() or "9000")
            self.controller.connect_to_host(
                self.host_input.text(),
                port,
                self.virtual_port_input.text(),
            )
