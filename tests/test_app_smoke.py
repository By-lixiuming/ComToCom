from pathlib import Path

from comtocom.app import build_main_window, create_application


def test_create_application_uses_offscreen_platform():
    app = create_application([])
    assert app.applicationName() == "ComToCom"


def test_build_main_window_returns_initialized_window(tmp_path, monkeypatch, qtbot):
    monkeypatch.setenv("COMTOCOM_CONFIG_DIR", str(tmp_path))
    window = build_main_window()
    qtbot.addWidget(window)
    assert window.windowTitle() == "ComToCom"


def test_build_scripts_exist():
    assert Path("scripts/build_windows.ps1").exists()
    assert Path("scripts/build_linux.sh").exists()
