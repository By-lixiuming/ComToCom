from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget


def parse_hex_string(text: str) -> bytes | None:
    """将 HEX 字符串解析为字节。支持空格分隔（48 65 6C）或连续写法（48656C）。

    返回 None 表示输入无效。
    """
    text = text.strip()
    if not text:
        return None
    # 去掉常见的 0x 前缀
    text = text.replace("0x", "").replace("0X", "")
    # 如果含有空格，按空格分隔解析
    if " " in text:
        parts = text.split()
    else:
        # 无空格时每两个字符一组
        parts = [text[i:i + 2] for i in range(0, len(text), 2)]
    try:
        return bytes.fromhex("".join(parts))
    except ValueError:
        return None


class DebugPanel(QWidget):
    """收发调试面板，提供收发数据显示和手动发送功能。"""

    connect_clicked = pyqtSignal()
    send_requested = pyqtSignal(bytes)

    def __init__(self, *, send_labels: list[str] | None = None, show_connect: bool = False, parent=None) -> None:
        """初始化调试面板。

        send_labels: 发送按钮标签列表，如 ["发到串口", "发到网络"]。
        show_connect: 是否显示连接/断开按钮。
        """
        super().__init__(parent)
        self._hex_mode = True
        self._connected = False
        if send_labels is None:
            send_labels = ["发到串口"]
        # 标题行：收发数据 + 清空按钮
        title_row = QHBoxLayout()
        title_row.addWidget(QLabel("收发数据："))
        title_row.addStretch()
        self.clear_button = QPushButton("清空数据")
        self.clear_button.clicked.connect(self._clear)
        title_row.addWidget(self.clear_button)
        # 收发数据显示区域
        self.data_text = QTextEdit()
        self.data_text.setReadOnly(True)
        self.data_text.setFontFamily("monospace")
        self.data_text.setMaximumHeight(150)
        # 发送区域
        self.send_input = QLineEdit()
        self.send_input.setPlaceholderText("48 65 6C 6C 6F（空格分隔的 HEX 字节）")
        self.send_buttons: list[QPushButton] = []
        send_row = QHBoxLayout()
        # 连接按钮（可选）
        self.connect_button: QPushButton | None = None
        if show_connect:
            self.connect_button = QPushButton("连接")
            self.connect_button.clicked.connect(self._on_connect)
            send_row.addWidget(self.connect_button)
        send_row.addWidget(self.send_input, stretch=1)
        for label in send_labels:
            btn = QPushButton(label)
            self.send_buttons.append(btn)
            send_row.addWidget(btn)
        # 选项行
        self.hex_checkbox = QCheckBox("HEX 模式")
        self.hex_checkbox.setChecked(True)
        self.hex_checkbox.toggled.connect(self._toggle_hex)
        option_row = QHBoxLayout()
        option_row.addWidget(self.hex_checkbox)
        option_row.addStretch()
        # 组装
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(title_row)
        layout.addWidget(self.data_text)
        layout.addWidget(QLabel("发送："))
        layout.addLayout(send_row)
        layout.addLayout(option_row)

    def set_connected(self, connected: bool) -> None:
        """设置连接状态，更新按钮文本。"""
        self._connected = connected
        if self.connect_button:
            self.connect_button.setText("断开" if connected else "连接")

    def get_send_bytes(self) -> bytes | None:
        """从发送输入框读取并解析 HEX 字节，无效时弹出提示并返回 None。"""
        text = self.send_input.text().strip()
        if not text:
            return None
        data = parse_hex_string(text)
        if data is None:
            from PyQt6.QtWidgets import QToolTip
            QToolTip.showText(
                self.send_input.mapToGlobal(self.send_input.rect().bottomLeft()),
                "无效的 HEX 格式，请输入如 48 65 6C 6C 6F",
                self.send_input,
            )
            self.send_input.setFocus()
            return None
        return data

    def append_data(self, data: bytes, direction: str) -> None:
        """追加显示收发数据。direction 为 'Rx' 或 'Tx'。"""
        self._append_data(direction, data)

    def _on_connect(self) -> None:
        self.connect_clicked.emit()

    def _append_data(self, direction: str, data: bytes) -> None:
        """追加一行收发数据。"""
        now = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        if self._hex_mode:
            content = data.hex(" ")
        else:
            try:
                content = data.decode("utf-8", errors="replace")
            except Exception:
                content = data.hex(" ")
        text = f"{now} {direction}: {content}\n"
        self.data_text.moveCursor(QTextCursor.MoveOperation.End)
        self.data_text.insertPlainText(text)
        scrollbar = self.data_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _toggle_hex(self, checked: bool) -> None:
        """切换 HEX 显示模式。"""
        self._hex_mode = checked

    def _clear(self) -> None:
        """清空收发数据区域。"""
        self.data_text.clear()
