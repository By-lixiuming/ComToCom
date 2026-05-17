from pathlib import Path

from comtocom.dependencies.checker import DependencyStatus, detect_windows_dependency


def test_detect_windows_dependency_returns_missing_when_setupc_absent(tmp_path: Path):
    status = detect_windows_dependency(tmp_path / "setupc.exe")
    assert status == DependencyStatus.MISSING
