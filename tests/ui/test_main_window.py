from PyQt6.QtWidgets import QLineEdit

from comtocom.ui.main_window import MainWindow


def test_main_window_switches_between_modes(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.mode_selector.currentText() == "物理机模式"

    window.mode_selector.setCurrentText("服务机模式")

    assert window.stack.currentIndex() == 1


def test_host_widget_contains_serial_and_port_fields(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)

    host_widget = window.stack.widget(0)
    assert host_widget.findChild(QLineEdit, "serial_port_input") is not None


def test_client_widget_exposes_status_label(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)

    client_widget = window.stack.widget(1)

    assert client_widget.status_label.text() == "未连接"


def test_host_widget_exposes_status_label(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)

    host_widget = window.stack.widget(0)

    assert host_widget.status_label.text() == "未启动"
