from __future__ import annotations
import pathlib

from typing import TYPE_CHECKING

from PyQt6.QtCore import QObject, Qt
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QMenu, QStyle, QSystemTrayIcon

if TYPE_CHECKING:
    from comtocom.ui.main_window import MainWindow


def _make_circle_icon(color: QColor, size: int = 22) -> QIcon:
    """用纯色圆形生成 QIcon，用于托盘状态指示。"""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(color)
    painter.setPen(Qt.PenStyle.NoPen)
    margin = 2
    painter.drawEllipse(margin, margin, size - 2 * margin, size - 2 * margin)
    painter.end()
    return QIcon(pixmap)


class TrayController(QObject):
    """系统托盘控制器，管理托盘图标的菜单和交互。"""

    def __init__(self, main_window: MainWindow) -> None:
        """初始化托盘控制器，创建托盘图标并绑定菜单信号。"""
        super().__init__()
        self.main_window = main_window
        self._running = False
        self._mode = ""
        # 默认图标：灰色圆 = 未运行
        _icon_dir = pathlib.Path(__file__).resolve().parent
        self._icon_stopped = QIcon(str(_icon_dir / "comtocom_stopped.ico"))
        self._icon_running = QIcon(str(_icon_dir / "comtocom_running.ico"))
        self.tray_icon = QSystemTrayIcon(self._icon_stopped)
        self.tray_icon.setToolTip("ComToCom - 已停止")
        # 构建菜单并绑定信号
        self._toggle_action: QAction | None = None
        self.tray_icon.setContextMenu(self._build_menu())
        # 双击托盘图标显示主窗口
        self.tray_icon.activated.connect(self._on_activated)

    def _build_menu(self) -> QMenu:
        """构建托盘右键菜单，包含显示、启停和退出选项。"""
        menu = QMenu()
        show_action = QAction("显示主窗口", menu)
        show_action.triggered.connect(self._show_window)
        menu.addAction(show_action)

        self._toggle_action = QAction("启动", menu)
        self._toggle_action.triggered.connect(self._toggle_service)
        menu.addAction(self._toggle_action)

        menu.addSeparator()

        quit_action = QAction("退出程序", menu)
        quit_action.triggered.connect(self._quit_application)
        menu.addAction(quit_action)
        return menu

    def update_state(self, running: bool, mode: str) -> None:
        """根据运行状态更新托盘图标和菜单文字。

        running: 是否正在运行
        mode: 当前模式名称（"物理机" 或 "服务机"）
        """
        self._running = running
        self._mode = mode
        if running:
            self.tray_icon.setIcon(self._icon_running)
            self.tray_icon.setToolTip(f"ComToCom - 运行中（{mode}）")
            if self._toggle_action:
                self._toggle_action.setText("停止")
        else:
            self.tray_icon.setIcon(self._icon_stopped)
            self.tray_icon.setToolTip("ComToCom - 已停止")
            if self._toggle_action:
                self._toggle_action.setText("启动")

    def show(self) -> None:
        """显示托盘图标。"""
        self.tray_icon.show()

    def _show_window(self) -> None:
        """显示并激活主窗口。"""
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()

    def _toggle_service(self) -> None:
        """根据当前模式切换服务启停状态。"""
        mode_index = self.main_window.mode_selector.currentIndex()
        if mode_index == 0:
            # 物理机模式：切换 Host 启停
            controller = self.main_window.host_controller
            if controller._running:
                controller.stop()
            else:
                host_widget = self.main_window.stack.widget(0)
                host_widget._on_start()
        else:
            # 服务机模式：切换 Client 连接/断开
            controller = self.main_window.client_controller
            if controller.runtime is not None:
                controller.disconnect()
            else:
                client_widget = self.main_window.stack.widget(1)
                client_widget._on_tcp_connect()

    def _quit_application(self) -> None:
        """退出应用程序，清理资源。"""
        # 停止可能运行的服务
        self.main_window.host_controller.stop()
        self.main_window.client_controller.disconnect()
        # 隐藏托盘图标
        self.tray_icon.hide()
        from PyQt6.QtWidgets import QApplication
        QApplication.quit()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """处理托盘图标激活事件，双击时显示主窗口。"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()
