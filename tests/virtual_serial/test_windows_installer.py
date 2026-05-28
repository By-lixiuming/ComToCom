from pathlib import Path
from unittest.mock import patch, MagicMock

from comtocom.virtual_serial.windows_installer import (
    detect_setupc,
    find_bundled_installer,
    install_com0com,
    run_installer,
)


def test_detect_setupc_returns_none_when_not_found():
    """setupc.exe 不存在时应返回 None。"""
    with patch("comtocom.virtual_serial.windows_installer.subprocess") as mock_sub:
        mock_sub.run.return_value = MagicMock(returncode=1, stdout="")
        with patch.dict("os.environ", {}, clear=True):
            result = detect_setupc()
    assert result is None


def test_detect_setupc_finds_via_env_var(tmp_path):
    """通过环境变量 COM0COM_PATH 找到 setupc.exe。"""
    setupc = tmp_path / "setupc.exe"
    setupc.touch()
    with patch.dict("os.environ", {"COM0COM_PATH": str(setupc)}):
        result = detect_setupc()
    assert result == setupc


def test_detect_setupc_finds_in_default_path():
    """在默认安装路径找到 setupc.exe。"""
    mock_path = MagicMock(spec=Path)
    mock_path.exists.return_value = True

    with patch("comtocom.virtual_serial.windows_installer.SETUPC_SEARCH_PATHS", [mock_path]):
        with patch.dict("os.environ", {}, clear=True):
            with patch("comtocom.virtual_serial.windows_installer.subprocess") as mock_sub:
                mock_sub.run.side_effect = FileNotFoundError
                result = detect_setupc()
    assert result == mock_path


def test_find_bundled_installer_returns_none_when_empty():
    """随包资源目录为空时返回 None。"""
    with patch("comtocom.virtual_serial.windows_installer._BUNDLED_DIR") as mock_dir:
        mock_dir.glob.return_value = []
        result = find_bundled_installer()
    assert result is None


def test_find_bundled_installer_returns_exe(tmp_path):
    """找到随包 exe 安装程序。"""
    installer = tmp_path / "setup_com0com.exe"
    installer.touch()
    with patch("comtocom.virtual_serial.windows_installer._BUNDLED_DIR", tmp_path):
        result = find_bundled_installer()
    assert result == installer


def test_run_installer_calls_powershell(tmp_path):
    """run_installer 应调用 PowerShell 提权执行。"""
    installer = tmp_path / "setup.exe"
    installer.touch()

    with patch("comtocom.virtual_serial.windows_installer.subprocess") as mock_sub:
        mock_sub.run.return_value = MagicMock(returncode=0)
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        result = run_installer(installer)

    assert result is True
    call_args = mock_sub.run.call_args[0][0]
    assert "powershell" in call_args
    assert "-Verb RunAs" in " ".join(call_args)


def test_install_com0com_returns_success_when_already_installed():
    """已安装时直接返回成功。"""
    with patch("comtocom.virtual_serial.windows_installer.detect_setupc") as mock_detect:
        mock_detect.return_value = Path("C:/com0com/setupc.exe")
        success, msg = install_com0com()
    assert success is True
    assert "已安装" in msg


def test_install_com0com_returns_failure_when_no_installer():
    """没有安装程序时返回失败。"""
    with patch("comtocom.virtual_serial.windows_installer.detect_setupc") as mock_detect:
        mock_detect.return_value = None
        with patch("comtocom.virtual_serial.windows_installer.find_bundled_installer") as mock_find:
            mock_find.return_value = None
            success, msg = install_com0com()
    assert success is False
    assert "未找到" in msg


def test_install_com0com_uses_user_provided_installer(tmp_path):
    """使用用户提供的安装包路径。"""
    installer = tmp_path / "my_setup.exe"
    installer.touch()

    with patch("comtocom.virtual_serial.windows_installer.detect_setupc") as mock_detect:
        # 第一次未安装，第二次安装后检测到
        mock_detect.side_effect = [None, Path("C:/com0com/setupc.exe")]
        with patch("comtocom.virtual_serial.windows_installer.run_installer") as mock_run:
            mock_run.return_value = True
            success, msg = install_com0com(user_installer_path=installer)

    assert success is True
    mock_run.assert_called_once_with(installer)


import subprocess  # noqa: E402 (needed for subprocess.TimeoutExpired reference)
