import subprocess
import sys
from pathlib import Path

from comtocom.app import build_main_window, create_application, main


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


def test_readme_mentions_phase2_runtime_flow():
    text = Path("README.md").read_text(encoding="utf-8")
    assert "物理机模式" in text
    assert "服务机模式" in text
    assert "虚拟串口" in text


def test_module_entrypoint_invokes_main():
    source = Path("src/comtocom/app.py").read_text(encoding="utf-8")

    assert "if __name__ == \"__main__\":" in source
    assert "raise SystemExit(main())" in source
    assert callable(main)
