from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget


class LogViewerWidget(QWidget):
    """日志查看器面板，展示运行时日志内容。"""

    def __init__(self, log_path: Path | None = None) -> None:
        """初始化日志查看器，创建文本区域和刷新按钮。"""
        super().__init__()
        self._log_path = log_path
        # 标题栏：标题 + 刷新按钮
        header = QHBoxLayout()
        header.addWidget(QLabel("运行日志"))
        self.refresh_button = QPushButton("刷新")
        self.refresh_button.clicked.connect(self.refresh)
        header.addStretch()
        header.addWidget(self.refresh_button)
        # 日志文本区域（只读）
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setFontFamily("monospace")
        # 主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(header)
        layout.addWidget(self.text_edit)
        # 初始化时若已有日志路径则立即加载
        if log_path is not None:
            self.refresh()

    def set_log_path(self, path: Path) -> None:
        """设置日志文件路径并刷新显示。"""
        self._log_path = path
        self.refresh()

    def refresh(self) -> None:
        """从日志文件读取内容并更新文本区域。"""
        if self._log_path is None or not self._log_path.exists():
            self.text_edit.setPlainText("")
            return
        content = self._log_path.read_text(encoding="utf-8")
        self.text_edit.setPlainText(content)
        # 自动滚动到底部
        scrollbar = self.text_edit.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
