from PyQt6.QtWidgets import QComboBox, QLineEdit

from comtocom.ui.main_window import MainWindow


def test_main_window_switches_between_modes(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.mode_selector.currentText() == "物理机模式"

    window.mode_selector.setCurrentText("服务机模式")

    assert window.stack.currentIndex() == 1


def test_host_widget_contains_serial_port_combo(qtbot):
    """HostWidget 应包含串口下拉选框和刷新按钮。"""
    window = MainWindow()
    qtbot.addWidget(window)

    host_widget = window.stack.widget(0)
    assert host_widget.findChild(QComboBox, "serial_port_combo") is not None
    assert host_widget.refresh_ports_button is not None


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


def test_host_widget_contains_serial_param_combos(qtbot):
    """HostWidget 应包含串口参数下拉框。"""
    window = MainWindow()
    qtbot.addWidget(window)

    host_widget = window.stack.widget(0)
    assert host_widget.findChild(QComboBox, "baudrate_combo") is not None
    assert host_widget.findChild(QComboBox, "data_bits_combo") is not None
    assert host_widget.findChild(QComboBox, "parity_combo") is not None
    assert host_widget.findChild(QComboBox, "stop_bits_combo") is not None


def test_client_widget_contains_serial_param_combos(qtbot):
    """ClientWidget 应包含串口参数下拉框。"""
    window = MainWindow()
    qtbot.addWidget(window)

    client_widget = window.stack.widget(1)
    assert client_widget.findChild(QComboBox, "baudrate_combo") is not None
    assert client_widget.findChild(QComboBox, "data_bits_combo") is not None
    assert client_widget.findChild(QComboBox, "parity_combo") is not None
    assert client_widget.findChild(QComboBox, "stop_bits_combo") is not None


def test_serial_param_combos_have_correct_defaults(qtbot):
    """串口参数下拉框默认值应为 115200/8/None/1。"""
    window = MainWindow()
    qtbot.addWidget(window)

    host_widget = window.stack.widget(0)
    assert host_widget.findChild(QComboBox, "baudrate_combo").currentText() == "115200"
    assert host_widget.findChild(QComboBox, "data_bits_combo").currentText() == "8"
    assert host_widget.findChild(QComboBox, "parity_combo").currentText() == "None"
    assert host_widget.findChild(QComboBox, "stop_bits_combo").currentText() == "1"
