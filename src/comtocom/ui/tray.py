from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon


class TrayController:
    def __init__(self, tray_icon: QSystemTrayIcon) -> None:
        self.tray_icon = tray_icon

    def build_menu(self) -> QMenu:
        menu = QMenu()
        menu.addAction(QAction("显示主窗口", menu))
        menu.addAction(QAction("启动或停止", menu))
        menu.addAction(QAction("退出程序", menu))
        return menu
