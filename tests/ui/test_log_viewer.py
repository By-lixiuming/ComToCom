from pathlib import Path

from PyQt6.QtWidgets import QPushButton, QTextEdit

from comtocom.ui.log_viewer import LogViewerWidget
from comtocom.ui.main_window import MainWindow


def test_log_viewer_widget_has_text_area_and_refresh_button(qtbot):
    """LogViewerWidget 应包含只读文本区域和刷新按钮。"""
    widget = LogViewerWidget()
    qtbot.addWidget(widget)

    assert isinstance(widget.text_edit, QTextEdit)
    assert widget.text_edit.isReadOnly()
    assert isinstance(widget.refresh_button, QPushButton)
    assert widget.refresh_button.text() == "刷新"


def test_log_viewer_shows_log_content(qtbot, tmp_path):
    """设置日志路径后应显示日志内容。"""
    log_path = tmp_path / "runtime.log"
    log_path.write_text("2026-05-28T10:00:00 服务启动\n2026-05-28T10:01:00 握手成功\n", encoding="utf-8")

    widget = LogViewerWidget(log_path=log_path)
    qtbot.addWidget(widget)

    assert "服务启动" in widget.text_edit.toPlainText()
    assert "握手成功" in widget.text_edit.toPlainText()


def test_log_viewer_refresh_updates_content(qtbot, tmp_path):
    """点击刷新后应读取最新日志内容。"""
    log_path = tmp_path / "runtime.log"
    log_path.write_text("第一行\n", encoding="utf-8")

    widget = LogViewerWidget(log_path=log_path)
    qtbot.addWidget(widget)

    assert "第一行" in widget.text_edit.toPlainText()

    # 追加内容后刷新
    log_path.write_text("第一行\n第二行\n", encoding="utf-8")
    widget.refresh()

    assert "第二行" in widget.text_edit.toPlainText()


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
