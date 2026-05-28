"""ComToCom 应用启动入口，负责创建 Qt 应用、构建主窗口并呈现。"""

from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtWidgets import QApplication

from comtocom.ui.main_window import MainWindow
from comtocom.ui.tray import TrayController
from comtocom.ui.viewmodels import AppContext


def create_application(argv: list[str]) -> QApplication:
    """创建 QApplication 实例，若已存在则复用已有实例。"""
    app = QApplication.instance()
    # 若尚未创建实例，则新建一个
    if app is None:
        app = QApplication(argv)
    app.setApplicationName("ComToCom")
    return app


def build_main_window() -> MainWindow:
    """构建主窗口，读取配置目录并初始化应用上下文。"""
    create_application([])
    config_dir = Path(os.environ.get("COMTOCOM_CONFIG_DIR", Path.home() / ".comtocom"))
    context = AppContext(config_dir)
    return MainWindow(context=context)


def centered_top_left(available: QRect, frame: QRect) -> QPoint:
    """计算窗口居中后的左上角坐标，基于可用屏幕区域和窗口几何。"""
    x = available.x() + (available.width() - frame.width()) // 2
    y = available.y() + (available.height() - frame.height()) // 2
    return QPoint(x, y)


def center_window_on_screen(window: MainWindow) -> None:
    """将窗口移动到当前屏幕可用区域的中央位置。"""
    frame = window.frameGeometry()
    screen = window.screen() or QApplication.primaryScreen()
    # 若无可用屏幕则放弃居中
    if screen is None:
        return
    available = screen.availableGeometry()
    frame.moveTopLeft(centered_top_left(available, frame))
    window.move(frame.topLeft())


def present_main_window(window: MainWindow) -> MainWindow:
    """显示主窗口并执行居中、前置、激活操作，确保启动时足够显眼。"""
    # 初始化系统托盘
    tray = TrayController(window)
    window._tray_controller = tray
    tray.show()
    window.show()
    center_window_on_screen(window)
    window.raise_()
    window.activateWindow()
    return window


def main() -> int:
    """应用入口函数，创建窗口、执行呈现策略并进入事件循环。"""
    app = create_application([])
    window = build_main_window()
    present_main_window(window)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
