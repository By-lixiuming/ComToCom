from __future__ import annotations

import subprocess
from pathlib import Path

from comtocom.virtual_serial.base import VirtualPortHandle


def build_setupc_install_command(port_name: str, peer_name: str | None = None) -> list[str]:
    """构建 setupc.exe 安装端口对的命令参数。

    Args:
        port_name: 面向第三方工具的虚拟串口名，如 COM9
        peer_name: 对端串口名，如 CNCB9。若为 None 则自动生成。
    """
    if peer_name is None:
        num = port_name.removeprefix("COM")
        peer_name = f"CNCB{num}"
    return [
        "setupc.exe",
        "install",
        port_name,
        peer_name,
        f"PortName={port_name}",
        f"PortName={peer_name}",
    ]


def build_setupc_remove_command(port_name: str, peer_name: str | None = None) -> list[str]:
    """构建 setupc.exe 移除端口对的命令参数。"""
    if peer_name is None:
        num = port_name.removeprefix("COM")
        peer_name = f"CNCB{num}"
    return ["setupc.exe", "remove", port_name, peer_name]


def _find_next_available_port(setupc_path: Path) -> str:
    """查找下一个可用的 COM 端口号。"""
    try:
        result = subprocess.run(
            [str(setupc_path), "list"],
            capture_output=True, text=True, timeout=10,
        )
        used = set()
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                line = line.strip()
                if line.startswith("COM"):
                    used.add(line)
        # 从 COM10 开始查找可用端口
        for i in range(10, 256):
            name = f"COM{i}"
            if name not in used:
                return name
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return "COM10"


class WindowsCom0comVirtualSerial:
    """Windows 平台基于 com0com 的虚拟串口适配器。"""

    def __init__(self, setupc_path: Path) -> None:
        """初始化适配器，指定 setupc.exe 路径。"""
        self.setupc_path = setupc_path
        # 记录已创建的端口对 {handle: (port_name, peer_name)}
        self._port_pairs: dict[int, tuple[str, str]] = {}

    def create_port(self, preferred_name: str) -> VirtualPortHandle:
        """创建虚拟串口端口对，返回面向第三方工具的端口句柄。"""
        # 确定端口名
        if preferred_name and preferred_name.startswith("COM"):
            port_name = preferred_name
        else:
            port_name = _find_next_available_port(self.setupc_path)

        num = port_name.removeprefix("COM")
        peer_name = f"CNCB{num}"

        # 执行 setupc.exe 创建端口对
        cmd = build_setupc_install_command(port_name, peer_name)
        cmd[0] = str(self.setupc_path)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"创建端口对失败: {result.stderr.strip()}")

        handle = VirtualPortHandle(
            display_name=port_name,
            system_name=port_name,
        )
        self._port_pairs[id(handle)] = (port_name, peer_name)
        return handle

    def close_port(self, handle: VirtualPortHandle) -> None:
        """移除虚拟串口端口对。"""
        pair = self._port_pairs.pop(id(handle), None)
        if pair is None:
            return
        port_name, peer_name = pair
        cmd = build_setupc_remove_command(port_name, peer_name)
        cmd[0] = str(self.setupc_path)
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
