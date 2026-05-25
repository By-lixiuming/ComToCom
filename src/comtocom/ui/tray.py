from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon


class TrayController:
    """系统托盘控制器，管理托盘图标的菜单和交互。"""

    def __init__(self, tray_icon: QSystemTrayIcon) -> None:
        """初始化托盘控制器，保存托盘图标引用。"""
        self.tray_icon = tray_icon

    def build_menu(self) -> QMenu:
        """构建托盘右键菜单，包含显示、启停和退出选项。"""
        menu = QMenu()
        # 添加主窗口显示、服务启停和程序退出三个菜单项
        menu.addAction(QAction("显示主窗口", menu))
        menu.addAction(QAction("启动或停止", menu))
        menu.addAction(QAction("退出程序", menu))
        return menu
