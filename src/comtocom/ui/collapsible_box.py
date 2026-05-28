from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class CollapsibleBox(QWidget):
    """可折叠/展开的容器组件，点击标题栏切换内容的显示与隐藏。"""

    def __init__(self, title: str = "", parent=None) -> None:
        super().__init__(parent)
        self._expanded = True
        # 标题栏
        self._header = QPushButton(f"▼ {title}")
        self._header.setStyleSheet("text-align: left; border: none; font-weight: bold; padding: 4px;")
        self._header.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header.clicked.connect(self._toggle)
        self._title = title
        # 内容区域
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        # 主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._header)
        layout.addWidget(self._content)

    def content_layout(self) -> QVBoxLayout:
        """返回内容区域的布局，用于添加子控件。"""
        return self._content_layout

    def _toggle(self) -> None:
        self._expanded = not self._expanded
        self._content.setVisible(self._expanded)
        arrow = "▼" if self._expanded else "▶"
        self._header.setText(f"{arrow} {self._title}")
