from __future__ import annotations

import platform
from enum import StrEnum
from pathlib import Path


class DependencyStatus(StrEnum):
    """依赖状态枚举：就绪、缺失、不支持的平台。"""
    READY = "ready"
    MISSING = "missing"
    UNSUPPORTED = "unsupported"


def detect_windows_dependency(setupc_path: Path) -> DependencyStatus:
    """检测 Windows 平台 setupc 依赖是否已安装。"""
    # 根据 setupc.exe 是否存在返回就绪或缺失状态
    return DependencyStatus.READY if setupc_path.exists() else DependencyStatus.MISSING


def detect_platform() -> str:
    """检测当前操作系统类型，返回小写格式的字符串。"""
    return platform.system().lower()
