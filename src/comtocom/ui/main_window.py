from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from comtocom.ui.client_widget import ClientWidget
from comtocom.ui.host_widget import HostWidget
from comtocom.ui.viewmodels import AppContext, ClientController, HostController


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext | None = None) -> None:
        super().__init__()
        self.context = context
        self.setWindowTitle("ComToCom")
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(["物理机模式", "服务机模式"])

        self.host_controller = HostController()
        self.client_controller = ClientController()

        self.stack = QStackedWidget()
        self.stack.addWidget(HostWidget(controller=self.host_controller))
        self.stack.addWidget(ClientWidget(controller=self.client_controller))

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(self.mode_selector)
        layout.addWidget(self.stack)
        self.setCentralWidget(container)
        self.mode_selector.currentIndexChanged.connect(self.stack.setCurrentIndex)
