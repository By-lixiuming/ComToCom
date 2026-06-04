from pathlib import Path
from unittest.mock import MagicMock, call, patch

from comtocom.virtual_serial.windows_com0com import (
    WindowsCom0comVirtualSerial,
    build_setupc_install_command,
    build_setupc_remove_command,
)


def test_build_setupc_install_command_uses_preferred_name():
    command = build_setupc_install_command("COM9")
    assert "COM9" in command
    assert "install" in command
    assert "CNCB9" in command


def test_build_setupc_install_command_with_custom_peer():
    command = build_setupc_install_command("COM5", "CNCB5")
    assert "COM5" in command
    assert "CNCB5" in command


def test_build_setupc_remove_command():
    command = build_setupc_remove_command("COM9")
    assert "remove" in command
    assert "COM9" in command
    assert "CNCB9" in command


def _make_mock_path():
    mock_path = MagicMock(spec=Path)
    mock_path.__str__ = lambda self: "C:/com0com/setupc.exe"
    mock_path.parent = Path("C:/com0com")
    return mock_path


def test_windows_com0com_create_port_calls_setupc():
    """create_port 应调用 setupc.exe install（无参数，自动分配）。"""
    mock_path = _make_mock_path()
    adapter = WindowsCom0comVirtualSerial(mock_path)

    # list(before) → 空, install → 成功, list(after) → COM10 CNCB10
    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.side_effect = [
            MagicMock(returncode=0, stdout=""),         # list before
            MagicMock(returncode=0, stdout=""),          # install
            MagicMock(returncode=0, stdout="COM10 CNCB10\n"),  # list after
        ]
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("COM10")

    assert handle.display_name == "COM10"
    assert handle.system_name == "COM10"


def test_windows_com0com_close_port_calls_setupc_remove():
    """close_port 应调用 setupc.exe 移除端口对并重启驱动。"""
    mock_path = _make_mock_path()
    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.side_effect = [
            MagicMock(returncode=0, stdout=""),              # list before
            MagicMock(returncode=0, stdout=""),              # install
            MagicMock(returncode=0, stdout="COM10 CNCB10\n"),  # list after
            MagicMock(returncode=0, stdout=""),              # remove (close_port)
            MagicMock(returncode=0, stdout=""),              # sc stop
            MagicMock(returncode=0, stdout=""),              # sc start
        ]
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("COM10")
        adapter.close_port(handle)

    calls = mock_sub.run.call_args_list
    assert len(calls) == 6
    remove_cmd = calls[3][0][0]
    assert "remove" in remove_cmd
    assert "COM10" in remove_cmd


def test_windows_com0com_create_port_raises_on_failure():
    """setupc.exe 返回非 0/1 时应抛出 RuntimeError。"""
    mock_path = _make_mock_path()
    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.side_effect = [
            MagicMock(returncode=0, stdout=""),   # list before
            MagicMock(returncode=2, stdout=""),    # install fails (exit=2)
        ]
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        try:
            adapter.create_port("COM10")
            assert False, "应抛出 RuntimeError"
        except RuntimeError as e:
            assert "失败" in str(e)


def test_windows_com0com_create_port_exit1_restarts_driver():
    """setupc.exe 返回 1（需重启）时应重启驱动而非报错。"""
    mock_path = _make_mock_path()
    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.side_effect = [
            MagicMock(returncode=0, stdout=""),              # list before
            MagicMock(returncode=1, stdout=""),              # install (needs reboot)
            MagicMock(returncode=0, stdout=""),              # sc stop com0com
            MagicMock(returncode=0, stdout=""),              # sc start com0com
            MagicMock(returncode=0, stdout="COM10 CNCB10\n"),  # list after
        ]
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("auto")

    assert handle.display_name == "COM10"


def test_windows_com0com_close_port_ignores_unknown_handle():
    """关闭未知 handle 不应报错。"""
    adapter = WindowsCom0comVirtualSerial(Path("C:/com0com/setupc.exe"))
    from comtocom.virtual_serial.base import VirtualPortHandle
    fake_handle = VirtualPortHandle(display_name="COM99", system_name="COM99")
    adapter.close_port(fake_handle)  # 不应抛异常


def test_windows_com0com_auto_assigns_port_from_list():
    """create_port 应从 setupc list 输出中读取自动分配的端口名。"""
    mock_path = _make_mock_path()
    adapter = WindowsCom0comVirtualSerial(mock_path)

    list_before = MagicMock(returncode=0, stdout="COM10 CNCB10\n")
    install_ok = MagicMock(returncode=0, stdout="")
    list_after = MagicMock(returncode=0, stdout="COM10 CNCB10\nCOM11 CNCB11\n")

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.side_effect = [list_before, install_ok, list_after]
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("auto")

    # 新增的是 COM11↔CNCB11
    assert handle.display_name == "COM11"


import subprocess  # noqa: E402
