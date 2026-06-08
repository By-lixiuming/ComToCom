from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QFileSystemWatcher
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget


class LogViewerWidget(QWidget):
    """日志查看器面板，实时展示运行时日志内容。"""

    def __init__(self, log_path: Path | None = None) -> None:
        """初始化日志查看器，创建文本区域和清空按钮。"""
        super().__init__()
        self._log_path: Path | None = None
        self._last_size: int = 0
        self._watcher = QFileSystemWatcher(self)
        self._watcher.fileChanged.connect(self._on_file_changed)
        # 标题栏：标题 + 清空按钮
        header = QHBoxLayout()
        header.addWidget(QLabel("运行日志"))
        self.clear_button = QPushButton("清空")
        self.clear_button.clicked.connect(self._clear)
        header.addStretch()
        header.addWidget(self.clear_button)
        # 日志文本区域（只读）
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setFontFamily("monospace")
        # 主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(header)
        layout.addWidget(self.text_edit)
        # 初始化时若已有日志路径则开始监听
        if log_path is not None:
            self.set_log_path(log_path)

    def set_log_path(self, path: Path) -> None:
        """设置日志文件路径并开始监听变化。"""
        # 移除旧的监听
        old = self._watcher.files()
        if old:
            self._watcher.removePaths(old)
        self._log_path = path
        self._last_size = 0
        # 如果文件已存在，从当前位置开始监听新写入
        if path.exists():
            self._last_size = path.stat().st_size
        # 无论文件是否存在都添加监听（文件创建后 watcher 也会收到信号）
        self._watcher.addPath(str(path))

    def _on_file_changed(self, path: str) -> None:
        """日志文件变化时，读取新增内容并追加显示。"""
        if self._log_path is None:
            return
        # 文件可能刚被创建，尝试读取
        if not self._log_path.exists():
            return
        try:
            new_size = self._log_path.stat().st_size
            if new_size < self._last_size:
                # 文件被截断（如日志轮转），从头读取
                self._last_size = 0
            with open(self._log_path, encoding="utf-8") as f:
                f.seek(self._last_size)
                new_content = f.read()
            self._last_size = new_size
            if new_content:
                self.text_edit.moveCursor(QTextCursor.MoveOperation.End)
                self.text_edit.insertPlainText(new_content)
                scrollbar = self.text_edit.verticalScrollBar()
                scrollbar.setValue(scrollbar.maximum())
        except OSError:
            pass
        # 文件变化后重新添加监听（某些系统会移除监听）
        if self._log_path.exists() and str(self._log_path) not in self._watcher.files():
            self._watcher.addPath(str(self._log_path))

    def _clear(self) -> None:
        """清空日志文本区域。"""
        self.text_edit.clear()
