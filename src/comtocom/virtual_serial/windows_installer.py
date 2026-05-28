from __future__ import annotations

import subprocess
from pathlib import Path


# com0com 默认安装路径
DEFAULT_INSTALL_DIR = Path("C:/Program Files/com0com")
# setupc.exe 常见搜索路径
SETUPC_SEARCH_PATHS = [
    DEFAULT_INSTALL_DIR / "setupc.exe",
    Path("C:/Program Files (x86)/com0com/setupc.exe"),
]
# 随包安装资源目录（相对于项目根目录）
_BUNDLED_DIR = Path(__file__).resolve().parent.parent.parent.parent / "bundled" / "com0com"


def detect_setupc() -> Path | None:
    """检测 setupc.exe 是否存在，返回路径或 None。

    搜索顺序：环境变量 COM0COM_PATH → 常见安装路径 → PATH。
    """
    import os
    # 1. 环境变量
    env_path = os.environ.get("COM0COM_PATH")
    if env_path:
        p = Path(env_path)
        if p.exists():
            return p
    # 2. 常见安装路径
    for p in SETUPC_SEARCH_PATHS:
        if p.exists():
            return p
    # 3. PATH 中搜索
    try:
        result = subprocess.run(
            ["where", "setupc.exe"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            first_line = result.stdout.strip().splitlines()[0]
            return Path(first_line)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


def find_bundled_installer() -> Path | None:
    """查找随包安装的 com0com 安装程序。"""
    for ext in ("exe", "msi"):
        for p in _BUNDLED_DIR.glob(f"*.{ext}"):
            return p
    return None


def run_installer(installer_path: Path) -> bool:
    """运行 com0com 安装程序（需管理员权限）。

    使用 PowerShell Start-Process -Verb RunAs 提权。
    返回 True 表示安装成功，False 表示失败或用户取消。
    """
    try:
        result = subprocess.run(
            [
                "powershell", "-Command",
                f'Start-Process -FilePath "{installer_path}" -Verb RunAs -Wait',
            ],
            capture_output=True, timeout=300,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def install_com0com(user_installer_path: Path | None = None) -> tuple[bool, str]:
    """一键引导安装 com0com。

    流程：
    1. 若已安装，直接返回成功
    2. 若提供了用户安装包路径，使用它
    3. 否则查找随包安装资源
    4. 都没有则提示用户

    返回 (成功与否, 消息)。
    """
    # 已安装
    if detect_setupc() is not None:
        return True, "com0com 已安装"

    # 使用用户提供的安装包
    installer = user_installer_path
    if installer is None:
        installer = find_bundled_installer()

    if installer is None:
        return False, "未找到 com0com 安装程序，请手动安装后重试"

    if not installer.exists():
        return False, f"安装程序不存在: {installer}"

    # 运行安装
    success = run_installer(installer)
    if success:
        # 安装后再次检测
        if detect_setupc() is not None:
            return True, "com0com 安装成功"
        return False, "安装完成但未检测到 setupc.exe，请检查安装路径"
    return False, "安装失败或用户取消"
