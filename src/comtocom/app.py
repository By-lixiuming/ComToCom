"""ComToCom 应用启动入口，负责创建 Qt 应用、构建主窗口并呈现。"""

from __future__ import annotations

import os
import struct
import tempfile
import zlib
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from comtocom.ui.main_window import MainWindow
from comtocom.ui.tray import TrayController
from comtocom.ui.viewmodels import AppContext


def _make_arrow_png() -> bytes:
    """纯 Python 生成 ▾ 箭头 PNG（10×6，透明背景 + #666 三角形）。"""
    w, h = 10, 6
    rows: list[bytes] = []
    for y in range(h):
        row = bytearray()
        half = 5 - y
        center = w // 2
        for x in range(w):
            if center - half <= x < center + half:
                row.extend((0x66, 0x66, 0x66, 255))
            else:
                row.extend((0, 0, 0, 0))
        rows.append(bytes(row))
    raw = b"".join(b"\x00" + row for row in rows)

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    out = b"\x89PNG\r\n\x1a\n"
    out += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    out += _chunk(b"IDAT", zlib.compress(raw))
    out += _chunk(b"IEND", b"")
    return out


def _register_arrow_resource() -> str:
    """将箭头 PNG 写入临时文件，返回路径。"""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    with open(path, "wb") as f:
        f.write(_make_arrow_png())
    return path.replace("\\", "/")


_ARROW_PATH = _register_arrow_resource()


def create_application(argv: list[str]) -> QApplication:
    """创建 QApplication 实例，若已存在则复用已有实例。"""
    app = QApplication.instance()
    if app is None:
        app = QApplication(argv)
    app.setApplicationName("ComToCom")
    app.setStyleSheet(_GLOBAL_QSS.replace("%ARROW_PATH%", _ARROW_PATH))
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "ui" / "comtocom.ico")))
    return app


_GLOBAL_QSS = """
    * {
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
        font-size: 13px;
    }
    QMainWindow {
        background: #f0f2f5;
    }
    QPushButton {
        padding: 6px 16px;
        border: 1px solid #c0c0c0;
        border-radius: 4px;
        background: #ffffff;
        color: #333;
    }
    QPushButton:hover {
        background: #e8e8e8;
        border-color: #a0a0a0;
    }
    QPushButton:pressed {
        background: #d0d0d0;
    }
    QLineEdit {
        padding: 5px 8px;
        border: 1px solid #c0c0c0;
        border-radius: 4px;
        background: #ffffff;
        selection-background-color: #4a90d9;
    }
    QLineEdit:focus {
        border-color: #4a90d9;
    }
    QComboBox {
        padding: 5px 8px;
        border: 1px solid #c0c0c0;
        border-radius: 4px;
        background: #ffffff;
        min-height: 20px;
    }
    QComboBox:focus {
        border-color: #4a90d9;
    }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 24px;
        border-left: 1px solid #d0d0d0;
        border-top-right-radius: 4px;
        border-bottom-right-radius: 4px;
        background: transparent;
    }
    QComboBox::drop-down:hover {
        background: #e8e8e8;
    }
    QComboBox::down-arrow {
        width: 10px;
        height: 6px;
        background: url("%ARROW_PATH%") no-repeat center;
    }
    QComboBox QAbstractItemView {
        border: 1px solid #c0c0c0;
        background: #ffffff;
        selection-background-color: #4a90d9;
        selection-color: #ffffff;
        outline: none;
        padding: 2px;
    }
    QComboBox QAbstractItemView::item {
        padding: 4px 8px;
        min-height: 22px;
    }
    QTextEdit {
        border: 1px solid #c0c0c0;
        border-radius: 4px;
        background: #ffffff;
        padding: 4px;
    }
    QCheckBox {
        spacing: 6px;
        color: #333;
    }
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border: 1px solid #c0c0c0;
        border-radius: 3px;
        background: #ffffff;
    }
    QCheckBox::indicator:checked {
        background: #4a90d9;
        border-color: #4a90d9;
    }
    QCheckBox::indicator:hover {
        border-color: #4a90d9;
    }
    QLabel {
        color: #333;
        background: transparent;
    }
    QToolTip {
        background: #333;
        color: #fff;
        border: none;
        padding: 6px 10px;
        border-radius: 4px;
        font-size: 12px;
    }
    QScrollBar:vertical {
        background: transparent;
        width: 8px;
        margin: 0;
    }
    QScrollBar::handle:vertical {
        background: #c0c0c0;
        min-height: 30px;
        border-radius: 4px;
    }
    QScrollBar::handle:vertical:hover {
        background: #a0a0a0;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0;
    }
    QScrollBar:horizontal {
        background: transparent;
        height: 8px;
        margin: 0;
    }
    QScrollBar::handle:horizontal {
        background: #c0c0c0;
        min-width: 30px;
        border-radius: 4px;
    }
    QScrollBar::handle:horizontal:hover {
        background: #a0a0a0;
    }
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
        width: 0;
    }
"""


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
    if screen is None:
        return
    available = screen.availableGeometry()
    frame.moveTopLeft(centered_top_left(available, frame))
    window.move(frame.topLeft())


def present_main_window(window: MainWindow) -> MainWindow:
    """显示主窗口并执行居中、前置、激活操作，确保启动时足够显眼。"""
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
