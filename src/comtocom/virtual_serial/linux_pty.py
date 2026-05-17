from __future__ import annotations

import os
import pty
from pathlib import Path

from comtocom.virtual_serial.base import VirtualPortHandle


class LinuxPtyVirtualSerial:
    def __init__(self, runtime_dir: Path) -> None:
        self.runtime_dir = runtime_dir

    def create_port(self, preferred_name: str) -> VirtualPortHandle:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        _master_fd, slave_fd = pty.openpty()
        slave_name = os.ttyname(slave_fd)
        link_path = self.runtime_dir / preferred_name
        if link_path.exists() or link_path.is_symlink():
            link_path.unlink()
        link_path.symlink_to(slave_name)
        return VirtualPortHandle(display_name=str(link_path), system_name=slave_name)
