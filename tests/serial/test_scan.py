import os
from unittest.mock import MagicMock, patch

from comtocom.serial.scan import SerialPortInfo, scan_serial_ports, _is_useful_port, _scan_pty_devices


def test_scan_serial_ports_returns_list():
    result = scan_serial_ports()
    assert isinstance(result, list)
    for item in result:
        assert isinstance(item, SerialPortInfo)


def test_is_useful_port_linux_ttyusb():
    port = MagicMock()
    port.device = "/dev/ttyUSB0"
    port.hwid = "USB VID:PID=1234:5678"
    with patch("comtocom.serial.scan.platform") as mock_platform:
        mock_platform.system.return_value = "Linux"
        assert _is_useful_port(port) is True


def test_is_useful_port_linux_ttyacm():
    port = MagicMock()
    port.device = "/dev/ttyACM0"
    port.hwid = "USB VID:PID=1234:5678"
    with patch("comtocom.serial.scan.platform") as mock_platform:
        mock_platform.system.return_value = "Linux"
        assert _is_useful_port(port) is True


def test_is_useful_port_linux_ttyS_no_hwid():
    port = MagicMock()
    port.device = "/dev/ttyS0"
    port.hwid = "n/a"
    with patch("comtocom.serial.scan.platform") as mock_platform:
        mock_platform.system.return_value = "Linux"
        assert _is_useful_port(port) is False


def test_is_useful_port_linux_ttyS_with_hwid():
    port = MagicMock()
    port.device = "/dev/ttyS0"
    port.hwid = "PNP0501"
    with patch("comtocom.serial.scan.platform") as mock_platform:
        mock_platform.system.return_value = "Linux"
        assert _is_useful_port(port) is True


def test_is_useful_port_windows():
    port = MagicMock()
    port.device = "COM3"
    port.hwid = "n/a"
    with patch("comtocom.serial.scan.platform") as mock_platform:
        mock_platform.system.return_value = "Windows"
        assert _is_useful_port(port) is True


def test_scan_pty_devices_returns_list():
    with patch("comtocom.serial.scan.os.path.isdir", return_value=True), \
         patch("comtocom.serial.scan.os.listdir", return_value=["0", "1", "3"]), \
         patch("comtocom.serial.scan.os.path.exists", return_value=True), \
         patch("comtocom.serial.scan.sys") as mock_sys:
        mock_sys.stdin.isatty.return_value = False
        result = _scan_pty_devices()
        assert isinstance(result, list)
        assert len(result) == 3
        for item in result:
            assert item.description == "PTY 虚拟串口"
            assert "/dev/pts/" in item.device


def test_scan_pty_devices_excludes_own_terminal():
    with patch("comtocom.serial.scan.os.path.isdir", return_value=True), \
         patch("comtocom.serial.scan.os.listdir", return_value=["0", "1", "3"]), \
         patch("comtocom.serial.scan.os.path.exists", return_value=True), \
         patch("comtocom.serial.scan.os.ttyname", return_value="/dev/pts/1"), \
         patch("comtocom.serial.scan.sys") as mock_sys:
        mock_sys.stdin.isatty.return_value = True
        mock_sys.stdin.fileno.return_value = 0
        result = _scan_pty_devices()
        devices = [item.device for item in result]
        assert "/dev/pts/1" not in devices
        assert len(result) == 2


def test_scan_pty_devices_pts_dir_missing():
    with patch("comtocom.serial.scan.os.path.isdir", return_value=False):
        result = _scan_pty_devices()
        assert result == []


def test_scan_serial_ports_includes_pty_on_linux():
    """scan_serial_ports 在 Linux 下应包含 PTY 设备。"""
    mock_port = MagicMock()
    mock_port.device = "/dev/ttyUSB0"
    mock_port.description = "USB Serial"
    mock_port.hwid = "USB VID:PID=1234:5678"

    with patch("comtocom.serial.scan.comports", return_value=[mock_port]), \
         patch("comtocom.serial.scan.platform") as mock_platform, \
         patch("comtocom.serial.scan.os.path.isdir", return_value=True), \
         patch("comtocom.serial.scan.os.listdir", return_value=["5"]), \
         patch("comtocom.serial.scan.os.path.exists", return_value=True), \
         patch("comtocom.serial.scan.sys") as mock_sys:
        mock_platform.system.return_value = "Linux"
        mock_sys.stdin.isatty.return_value = False
        result = scan_serial_ports()
        devices = [item.device for item in result]
        assert "/dev/ttyUSB0" in devices
        assert "/dev/pts/5" in devices


def test_scan_serial_ports_no_duplicate_pty():
    """PTY 设备如果已存在于 comports 结果中，不应重复添加。"""
    mock_port = MagicMock()
    mock_port.device = "/dev/pts/5"
    mock_port.description = "Existing PTY"
    mock_port.hwid = "n/a"

    with patch("comtocom.serial.scan.comports", return_value=[mock_port]), \
         patch("comtocom.serial.scan.platform") as mock_platform, \
         patch("comtocom.serial.scan.os.path.isdir", return_value=True), \
         patch("comtocom.serial.scan.os.listdir", return_value=["5"]), \
         patch("comtocom.serial.scan.os.path.exists", return_value=True), \
         patch("comtocom.serial.scan.sys") as mock_sys:
        mock_platform.system.return_value = "Linux"
        mock_sys.stdin.isatty.return_value = False
        result = scan_serial_ports()
        devices = [item.device for item in result]
        assert devices.count("/dev/pts/5") == 1
