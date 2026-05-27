from pathlib import Path

from comtocom.virtual_serial.linux_pty import LinuxPtyVirtualSerial


def test_linux_pty_virtual_serial_creates_symlink(tmp_path: Path):
    adapter = LinuxPtyVirtualSerial(runtime_dir=tmp_path)

    port = adapter.create_port("ttyC2C0")

    assert port.display_name.endswith("ttyC2C0")
    assert Path(port.display_name).exists()


def test_linux_pty_virtual_serial_close_cleans_up_master_fd(tmp_path: Path):
    adapter = LinuxPtyVirtualSerial(runtime_dir=tmp_path)
    port = adapter.create_port("ttyC2C0")

    adapter.close_port(port)

    assert adapter.master_fd is None


def test_linux_pty_create_port_provides_reader_writer(tmp_path):
    """创建的虚拟串口 handle 包含可读写的 file-like 对象。"""
    from comtocom.virtual_serial.linux_pty import LinuxPtyVirtualSerial

    pty = LinuxPtyVirtualSerial(tmp_path)
    handle = pty.create_port("test_port")

    assert handle.reader is not None
    assert handle.writer is not None
    # reader 和 writer 应是同一个双向 fd
    assert handle.reader is handle.writer

    pty.close_port(handle)
