from __future__ import annotations

from pathlib import Path

from comtocom.dependencies.checker import detect_platform
from comtocom.virtual_serial.base import VirtualPortHandle


class VirtualSerialAdapter:
    """虚拟串口适配器协议，定义平台无关的创建和关闭接口。"""

    def create_port(self, preferred_name: str) -> VirtualPortHandle:
        """创建虚拟串口，返回句柄。"""
        raise NotImplementedError

    def close_port(self, handle: VirtualPortHandle) -> None:
        """关闭虚拟串口，释放平台资源。"""
        raise NotImplementedError


def create_virtual_serial(runtime_dir: Path) -> VirtualSerialAdapter:
    """根据当前平台创建虚拟串口适配器。

    Linux: 返回 LinuxPtyVirtualSerial
    Windows: 检测 com0com 可用性，不可用时抛出 RuntimeError
    """
    platform_name = detect_platform()
    if platform_name == "linux":
        from comtocom.virtual_serial.linux_pty import LinuxPtyVirtualSerial
        return LinuxPtyVirtualSerial(runtime_dir)
    if platform_name == "windows":
        from comtocom.virtual_serial.windows_installer import detect_setupc
        setupc_path = detect_setupc()
        if setupc_path is None:
            raise RuntimeError(
                "com0com 未安装，请先手动安装 com0com 后重试。"
            )
        from comtocom.virtual_serial.windows_com0com import WindowsCom0comVirtualSerial
        return WindowsCom0comVirtualSerial(setupc_path)
    raise RuntimeError(f"不支持的平台: {platform_name}")
