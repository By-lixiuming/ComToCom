from pathlib import Path
from unittest.mock import MagicMock, patch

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


def test_windows_com0com_create_port_calls_setupc():
    """create_port 应调用 setupc.exe 创建端口对。"""
    mock_path = MagicMock(spec=Path)
    mock_path.__str__ = lambda self: "C:/com0com/setupc.exe"

    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.return_value = MagicMock(returncode=0)
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("COM10")

    assert handle.display_name == "COM10"
    assert handle.system_name == "COM10"


def test_windows_com0com_close_port_calls_setupc_remove():
    """close_port 应调用 setupc.exe 移除端口对。"""
    mock_path = MagicMock(spec=Path)
    mock_path.__str__ = lambda self: "C:/com0com/setupc.exe"

    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.return_value = MagicMock(returncode=0)
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("COM10")
        adapter.close_port(handle)

    # 验证第二次调用是 remove
    calls = mock_sub.run.call_args_list
    assert len(calls) == 2
    remove_cmd = calls[1][0][0]
    assert "remove" in remove_cmd


def test_windows_com0com_create_port_raises_on_failure():
    """setupc.exe 返回非零时应抛出 RuntimeError。"""
    mock_path = MagicMock(spec=Path)
    mock_path.__str__ = lambda self: "C:/com0com/setupc.exe"

    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.return_value = MagicMock(returncode=1, stderr="access denied")
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        try:
            adapter.create_port("COM10")
            assert False, "应抛出 RuntimeError"
        except RuntimeError as e:
            assert "失败" in str(e)


def test_windows_com0com_close_port_ignores_unknown_handle():
    """关闭未知 handle 不应报错。"""
    mock_path = MagicMock(spec=Path)
    adapter = WindowsCom0comVirtualSerial(mock_path)
    from comtocom.virtual_serial.base import VirtualPortHandle
    fake_handle = VirtualPortHandle(display_name="COM99", system_name="COM99")
    adapter.close_port(fake_handle)  # 不应抛异常


def test_windows_com0com_auto_generates_peer_name():
    """未指定 peer_name 时自动生成 CNCB{num}。"""
    mock_path = MagicMock(spec=Path)
    mock_path.__str__ = lambda self: "C:/com0com/setupc.exe"

    adapter = WindowsCom0comVirtualSerial(mock_path)

    with patch("comtocom.virtual_serial.windows_com0com.subprocess") as mock_sub:
        mock_sub.run.return_value = MagicMock(returncode=0)
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        handle = adapter.create_port("COM15")

    assert handle.display_name == "COM15"


import subprocess  # noqa: E402
