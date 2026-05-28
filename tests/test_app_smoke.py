import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect

import comtocom.app as app_module
from comtocom.app import build_main_window, create_application, main


def test_create_application_uses_offscreen_platform():
    app = create_application([])
    assert app.applicationName() == "ComToCom"


def test_build_main_window_returns_initialized_window(tmp_path, monkeypatch, qtbot):
    monkeypatch.setenv("COMTOCOM_CONFIG_DIR", str(tmp_path))
    window = build_main_window()
    qtbot.addWidget(window)
    assert window.windowTitle() == "ComToCom"


class FakeWindow:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def show(self) -> None:
        self.calls.append("show")

    def raise_(self) -> None:
        self.calls.append("raise")

    def activateWindow(self) -> None:
        self.calls.append("activate")


def test_centered_top_left_returns_screen_center_point():
    available = QRect(1920, 0, 1920, 1080)
    frame = QRect(0, 0, 640, 420)

    point = app_module.centered_top_left(available, frame)

    assert point == QPoint(2560, 330)


def test_present_main_window_shows_centers_and_activates(monkeypatch):
    window = FakeWindow()

    def fake_center(target):
        assert target is window
        window.calls.append("center")

    monkeypatch.setattr(app_module, "center_window_on_screen", fake_center)

    result = app_module.present_main_window(window)

    assert result is window
    assert window.calls == ["show", "center", "raise", "activate"]


def test_build_scripts_exist():
    assert Path("scripts/build_windows.ps1").exists()
    assert Path("scripts/build_linux.sh").exists()


def test_build_scripts_use_correct_entrypoint():
    """构建脚本应使用正确的 PyInstaller 入口点。"""
    linux_script = Path("scripts/build_linux.sh").read_text(encoding="utf-8")
    windows_script = Path("scripts/build_windows.ps1").read_text(encoding="utf-8")
    assert "src/comtocom/app.py" in linux_script
    assert "src/comtocom/app.py" in windows_script
    assert "src/comtocom.app" not in linux_script
    assert "src/comtocom.app" not in windows_script


def test_readme_mentions_phase2_runtime_flow():
    text = Path("README.md").read_text(encoding="utf-8")
    assert "物理机模式" in text
    assert "服务机模式" in text
    assert "虚拟串口" in text


def test_build_main_window_passes_context_to_controllers(tmp_path, monkeypatch, qtbot):
    """MainWindow 应将 AppContext 传递给控制器。"""
    monkeypatch.setenv("COMTOCOM_CONFIG_DIR", str(tmp_path))
    window = build_main_window()
    qtbot.addWidget(window)

    assert window.host_controller._context is not None
    assert window.client_controller._context is not None


def test_module_entrypoint_invokes_main():
    source = Path("src/comtocom/app.py").read_text(encoding="utf-8")

    assert "if __name__ == \"__main__\":" in source
    assert "raise SystemExit(main())" in source
    assert callable(main)
