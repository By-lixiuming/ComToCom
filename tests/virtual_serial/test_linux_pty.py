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
