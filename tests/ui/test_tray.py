from PyQt6.QtWidgets import QSystemTrayIcon

from comtocom.ui.main_window import MainWindow
from comtocom.ui.tray import TrayController


def test_tray_controller_creates_tray_icon(qtbot):
    """TrayController 应创建 QSystemTrayIcon。"""
    window = MainWindow()
    qtbot.addWidget(window)

    tray = TrayController(window)

    assert isinstance(tray.tray_icon, QSystemTrayIcon)
    assert tray.tray_icon.toolTip() == "ComToCom"


def test_tray_menu_has_three_actions(qtbot):
    """托盘右键菜单应包含三个操作项。"""
    window = MainWindow()
    qtbot.addWidget(window)

    tray = TrayController(window)
    menu = tray.tray_icon.contextMenu()

    actions = menu.actions()
    # 过滤掉 separator
    real_actions = [a for a in actions if not a.isSeparator()]
    assert len(real_actions) == 3
    assert real_actions[0].text() == "显示主窗口"
    assert real_actions[1].text() == "启动或停止"
    assert real_actions[2].text() == "退出程序"


def test_show_window_brings_window_to_front(qtbot):
    """调用 _show_window 应显示并激活主窗口。"""
    window = MainWindow()
    qtbot.addWidget(window)
    window.hide()

    tray = TrayController(window)
    tray._show_window()

    assert window.isVisible()


def test_main_window_hides_on_close_when_tray_active(qtbot):
    """有托盘控制器时，关闭窗口应隐藏而非退出。"""
    window = MainWindow()
    qtbot.addWidget(window)
    tray = TrayController(window)
    window._tray_controller = tray

    window.close()

    assert not window.isVisible()


def test_main_window_closes_normally_without_tray(qtbot):
    """无托盘控制器时，关闭窗口应正常关闭。"""
    window = MainWindow()
    qtbot.addWidget(window)

    # 不设置 _tray_controller，直接关闭
    window.close()

    assert not window.isVisible()
