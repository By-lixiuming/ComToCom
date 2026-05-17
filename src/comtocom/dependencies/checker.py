from __future__ import annotations

import platform
from enum import StrEnum
from pathlib import Path


class DependencyStatus(StrEnum):
    READY = "ready"
    MISSING = "missing"
    UNSUPPORTED = "unsupported"


def detect_windows_dependency(setupc_path: Path) -> DependencyStatus:
    return DependencyStatus.READY if setupc_path.exists() else DependencyStatus.MISSING


def detect_platform() -> str:
    return platform.system().lower()
