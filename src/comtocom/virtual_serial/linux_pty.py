from __future__ import annotations

import os
import pty
from pathlib import Path

from comtocom.virtual_serial.base import VirtualPortHandle


class LinuxPtyVirtualSerial:
    """Linux 平台基于 PTY 的虚拟串口实现，使用伪终端创建设备。"""

    def __init__(self, runtime_dir: Path) -> None:
        """初始化 PTY 虚拟串口，指定运行时目录。"""
        self.runtime_dir = runtime_dir
        self.master_fd: int | None = None

    def create_port(self, preferred_name: str) -> VirtualPortHandle:
        """创建虚拟串口，返回包含显示名称和系统名称的句柄。"""
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        master_fd, slave_fd = pty.openpty()
        self.master_fd = master_fd
        # 将 master_fd 包装为 file-like 对象供桥接使用
        master_io = os.fdopen(master_fd, "r+b", buffering=0, closefd=False)
        slave_name = os.ttyname(slave_fd)
        link_path = self.runtime_dir / preferred_name
        # 若符号链接已存在，先删除再重新创建
        if link_path.exists() or link_path.is_symlink():
            link_path.unlink()
        link_path.symlink_to(slave_name)
        return VirtualPortHandle(
            display_name=str(link_path),
            system_name=slave_name,
            reader=master_io,
            writer=master_io,
        )

    def close_port(self, port: VirtualPortHandle) -> None:
        """关闭虚拟串口，释放 PTY 并清理符号链接。"""
        # 若主设备文件描述符存在，关闭之
        if self.master_fd is not None:
            os.close(self.master_fd)
            self.master_fd = None
        symlink = Path(port.display_name)
        # 若符号链接仍存在，删除之
        if symlink.is_symlink():
            symlink.unlink()
