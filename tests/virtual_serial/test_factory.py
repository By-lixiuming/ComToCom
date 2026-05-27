from pathlib import Path

from comtocom.virtual_serial.factory import create_virtual_serial
from comtocom.virtual_serial.linux_pty import LinuxPtyVirtualSerial


def test_create_virtual_serial_returns_linux_pty_on_linux(tmp_path: Path):
    """在 Linux 平台下，工厂应返回 LinuxPtyVirtualSerial 实例。"""
    import platform
    if platform.system().lower() != "linux":
        return  # 仅在 Linux 下运行

    adapter = create_virtual_serial(tmp_path)

    assert isinstance(adapter, LinuxPtyVirtualSerial)


def test_create_virtual_serial_creates_working_port(tmp_path: Path):
    """工厂返回的适配器能成功创建虚拟串口。"""
    import platform
    if platform.system().lower() != "linux":
        return

    adapter = create_virtual_serial(tmp_path)
    handle = adapter.create_port("test_pty")

    assert handle.display_name
    assert handle.system_name
    assert handle.reader is not None
    assert handle.writer is not None

    adapter.close_port(handle)
