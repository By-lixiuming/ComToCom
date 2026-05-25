from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from comtocom.ui.client_widget import ClientWidget
from comtocom.ui.host_widget import HostWidget
from comtocom.ui.viewmodels import AppContext, ClientController, HostController


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext | None = None) -> None:
        """初始化主窗口，设置模式选择、控制器和 UI 布局。"""
        super().__init__()
        self.context = context
        self.setWindowTitle("ComToCom")
        # 创建模式切换下拉框并填充选项
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(["物理机模式", "服务机模式"])

        # 创建物理机端和服务机端控制器
        self.host_controller = HostController()
        self.client_controller = ClientController()

        # 创建堆叠窗口部件，分别承载物理机模式和服务机模式的面板
        self.stack = QStackedWidget()
        self.stack.addWidget(HostWidget(controller=self.host_controller))
        self.stack.addWidget(ClientWidget(controller=self.client_controller))

        # 构建主布局容器，顶部为模式下拉框，下方为堆叠面板
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(self.mode_selector)
        layout.addWidget(self.stack)
        self.setCentralWidget(container)
        # 模式切换时自动切换对应的堆叠面板
        self.mode_selector.currentIndexChanged.connect(self.stack.setCurrentIndex)
