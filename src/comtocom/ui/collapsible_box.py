from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtWidgets import QPushButton, QVBoxLayout, QWidget

_HEADER_QSS = """
    QPushButton {
        text-align: left;
        border: none;
        border-left: 3px solid #4a90d9;
        border-radius: 0;
        padding: 8px 8px 8px 10px;
        font-weight: bold;
        font-size: 14px;
        color: #222;
        background: transparent;
    }
    QPushButton:hover {
        background: rgba(74, 144, 217, 0.08);
    }
"""


class CollapsibleBox(QWidget):
    """可折叠/展开的容器组件，点击标题栏切换内容的显示与隐藏。"""

    def __init__(self, title: str = "", parent=None) -> None:
        super().__init__(parent)
        self._expanded = True
        self._title = title
        # 标题栏
        self._header = QPushButton()
        self._header.setStyleSheet(_HEADER_QSS)
        self._header.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header.clicked.connect(self._toggle)
        # 内容区域
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(12, 4, 4, 4)
        # 主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._header)
        layout.addWidget(self._content)
        self._update_arrow()

    def content_layout(self) -> QVBoxLayout:
        """返回内容区域的布局，用于添加子控件。"""
        return self._content_layout

    def sizeHint(self) -> QSize:
        """折叠时仅返回标题栏高度，展开时返回完整高度。"""
        header_h = self._header.sizeHint().height()
        if not self._expanded:
            return QSize(super().sizeHint().width(), header_h)
        content_h = self._content.sizeHint().height()
        margins = self.layout().contentsMargins()
        return QSize(super().sizeHint().width(), header_h + content_h + margins.top() + margins.bottom())

    def _toggle(self) -> None:
        self._expanded = not self._expanded
        if self._expanded:
            self._content.setMaximumHeight(16777215)
            self._content.setVisible(True)
        else:
            self._content.setVisible(False)
            self._content.setMaximumHeight(0)
        self._update_arrow()
        QTimer.singleShot(0, self._shrink_to_fit)

    def _update_arrow(self) -> None:
        arrow = "▼" if self._expanded else "▶"
        self._header.setText(f"  {arrow}  {self._title}")

    def _shrink_to_fit(self) -> None:
        """强制窗口高度收缩到内容实际所需尺寸。"""
        win = self.window()
        if win is None:
            return
        scroll = win.centralWidget()
        if scroll is None:
            win.adjustSize()
            return
        content = scroll.widget()
        if content is None:
            return
        # 允许内容收缩到 0 高度（QScrollArea 默认会阻止收缩）
        content.setMinimumHeight(0)
        # 计算内容区域的理想高度
        ideal_h = content.sizeHint().height() + 4
        frame_extra = win.frameGeometry().height() - win.geometry().height()
        target_h = max(ideal_h + frame_extra, win.minimumHeight())
        # 仅当窗口比理想高度大时才收缩
        curr_h = win.height()
        if curr_h > target_h:
            win.resize(win.width(), target_h)
