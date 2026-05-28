from pathlib import Path

from PyQt6.QtWidgets import QPushButton, QTextEdit

from comtocom.ui.log_viewer import LogViewerWidget
from comtocom.ui.main_window import MainWindow


def test_log_viewer_widget_has_text_area_and_clear_button(qtbot):
    """LogViewerWidget 应包含只读文本区域和清空按钮。"""
    widget = LogViewerWidget()
    qtbot.addWidget(widget)

    assert isinstance(widget.text_edit, QTextEdit)
    assert widget.text_edit.isReadOnly()
    assert isinstance(widget.clear_button, QPushButton)
    assert widget.clear_button.text() == "清空"


def test_log_viewer_does_not_load_history_on_init(qtbot, tmp_path):
    """设置日志路径后不应加载历史内容。"""
    log_path = tmp_path / "runtime.log"
    log_path.write_text("2026-05-28T10:00:00 服务启动\n2026-05-28T10:01:00 握手成功\n", encoding="utf-8")

    widget = LogViewerWidget(log_path=log_path)
    qtbot.addWidget(widget)

    # 实时模式下不加载历史，只监听新写入
    assert widget.text_edit.toPlainText() == ""


def test_log_viewer_clear_button_clears_content(qtbot):
    """点击清空按钮后应清空文本区域。"""
    widget = LogViewerWidget()
    qtbot.addWidget(widget)
    widget.text_edit.setPlainText("一些日志内容")

    widget.clear_button.click()

    assert widget.text_edit.toPlainText() == ""


def test_log_viewer_empty_when_no_log_file(qtbot):
    """日志文件不存在时应显示空内容。"""
    widget = LogViewerWidget(log_path=Path("/nonexistent/runtime.log"))
    qtbot.addWidget(widget)

    assert widget.text_edit.toPlainText() == ""


def test_main_window_contains_log_viewer(qtbot):
    """MainWindow 应包含日志查看器。"""
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.log_viewer is not None
    assert isinstance(window.log_viewer, LogViewerWidget)
