from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtWidgets import QApplication

from comtocom.ui.main_window import MainWindow
from comtocom.ui.viewmodels import AppContext


def create_application(argv: list[str]) -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(argv)
    app.setApplicationName("ComToCom")
    return app


def build_main_window() -> MainWindow:
    create_application([])
    config_dir = Path(os.environ.get("COMTOCOM_CONFIG_DIR", Path.home() / ".comtocom"))
    context = AppContext(config_dir)
    return MainWindow(context=context)


def centered_top_left(available: QRect, frame: QRect) -> QPoint:
    x = available.x() + (available.width() - frame.width()) // 2
    y = available.y() + (available.height() - frame.height()) // 2
    return QPoint(x, y)


def center_window_on_screen(window: MainWindow) -> None:
    frame = window.frameGeometry()
    screen = window.screen() or QApplication.primaryScreen()
    if screen is None:
        return
    available = screen.availableGeometry()
    frame.moveTopLeft(centered_top_left(available, frame))
    window.move(frame.topLeft())


def present_main_window(window: MainWindow) -> MainWindow:
    window.show()
    center_window_on_screen(window)
    window.raise_()
    window.activateWindow()
    return window


def main() -> int:
    app = create_application([])
    window = build_main_window()
    present_main_window(window)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
