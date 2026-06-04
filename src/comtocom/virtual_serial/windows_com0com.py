from __future__ import annotations

import ctypes
import ctypes.wintypes
import subprocess
from pathlib import Path

from comtocom.virtual_serial.base import VirtualPortHandle

# ShellExecuteExW 所需常量
_SEE_NOCLOSEPROCESS = 0x00000040
_INFINITE = 0xFFFFFFFF


class _SHELLEXECUTEINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.wintypes.DWORD),
        ("fMask", ctypes.wintypes.ULONG),
        ("hwnd", ctypes.wintypes.HWND),
        ("lpVerb", ctypes.c_wchar_p),
        ("lpFile", ctypes.c_wchar_p),
        ("lpParameters", ctypes.c_wchar_p),
        ("lpDirectory", ctypes.c_wchar_p),
        ("nShow", ctypes.c_int),
        ("hInstApp", ctypes.wintypes.HINSTANCE),
        ("lpIDList", ctypes.c_void_p),
        ("lpClass", ctypes.c_wchar_p),
        ("hkeyClass", ctypes.wintypes.HKEY),
        ("dwHotKey", ctypes.wintypes.DWORD),
        ("hIconOrMonitor", ctypes.wintypes.HANDLE),
        ("hProcess", ctypes.wintypes.HANDLE),
    ]


def _run_elevated(exe: str, args: str, *, timeout: int = 30) -> int:
    """以管理员权限运行程序，返回进程退出码。若已具备管理员权限则直接运行。"""
    cwd = str(Path(exe).parent)

    try:
        result = subprocess.run(
            [exe, *args.split()],
            capture_output=True, text=True, timeout=timeout, cwd=cwd,
        )
        return result.returncode
    except OSError as exc:
        if exc.winerror != 740:
            raise

    sei = _SHELLEXECUTEINFO()
    sei.cbSize = ctypes.sizeof(_SHELLEXECUTEINFO)
    sei.fMask = _SEE_NOCLOSEPROCESS
    sei.lpVerb = "runas"
    sei.lpFile = exe
    sei.lpParameters = args
    sei.lpDirectory = cwd
    sei.nShow = 0  # SW_HIDE

    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):
        raise RuntimeError(f"提权启动 {exe} 失败，请以管理员身份运行应用。")

    ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, _INFINITE)
    exit_code = ctypes.wintypes.DWORD()
    ctypes.windll.kernel32.GetExitCodeProcess(sei.hProcess, ctypes.byref(exit_code))
    ctypes.windll.kernel32.CloseHandle(sei.hProcess)
    return exit_code.value


def _restart_com0com_driver() -> None:
    """重启 com0com 驱动服务，使新增/移除的端口立即生效（无需重启系统）。"""
    _run_elevated("sc.exe", "stop com0com", timeout=10)
    _run_elevated("sc.exe", "start com0com", timeout=10)


def _list_port_pairs(setupc_path: Path) -> list[tuple[str, str]]:
    """运行 setupc.exe list，解析已有端口对列表。"""
    try:
        result = subprocess.run(
            [str(setupc_path), "list"],
            capture_output=True, text=True, timeout=10,
            cwd=str(setupc_path.parent),
        )
        if result.returncode != 0:
            return []
        pairs = []
        for line in result.stdout.splitlines():
            line = line.strip()
            # setupc list 输出格式通常为: "CNCB0 PortName=COM10" 或 "COM10 - CNCB10"
            parts = line.split()
            if len(parts) >= 2:
                pairs.append((parts[0], parts[1]))
        return pairs
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return []


def _find_next_available_port(setupc_path: Path) -> str:
    """查找下一个可用的 COM 端口号（仅用于预测，非精确结果）。"""
    try:
        result = subprocess.run(
            [str(setupc_path), "list"],
            capture_output=True, text=True, timeout=10,
            cwd=str(setupc_path.parent),
        )
        if result.returncode == 0:
            used = set()
            for line in result.stdout.splitlines():
                line = line.strip()
                if line.startswith("COM"):
                    used.add(line.split()[0])
            for i in range(10, 256):
                name = f"COM{i}"
                if name not in used:
                    return name
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass
    return "COM10"


def build_setupc_install_command(port_name: str, peer_name: str | None = None) -> list[str]:
    """构建 setupc.exe 安装端口对的命令参数。

    Args:
        port_name: 面向第三方工具的虚拟串口名，如 COM9
        peer_name: 对端串口名，如 CNCB9。若为 None 则自动生成。
    """
    if peer_name is None:
        num = port_name.removeprefix("COM")
        peer_name = f"CNCB{num}"
    return [
        "setupc.exe",
        "install",
        port_name,
        peer_name,
        f"PortName={port_name}",
        f"PortName={peer_name}",
    ]


def build_setupc_remove_command(port_name: str, peer_name: str | None = None) -> list[str]:
    """构建 setupc.exe 移除端口对的命令参数。"""
    if peer_name is None:
        num = port_name.removeprefix("COM")
        peer_name = f"CNCB{num}"
    return ["setupc.exe", "remove", port_name, peer_name]


class WindowsCom0comVirtualSerial:
    """Windows 平台基于 com0com 的虚拟串口适配器。"""

    def __init__(self, setupc_path: Path) -> None:
        """初始化适配器，指定 setupc.exe 路径。"""
        self.setupc_path = setupc_path
        # 记录已创建的端口对 {handle_id: (port_name, peer_name)}
        self._port_pairs: dict[int, tuple[str, str]] = {}

    def create_port(self, preferred_name: str) -> VirtualPortHandle:
        """创建虚拟串口端口对，返回面向第三方工具的端口句柄。

        采用 com0com 自动分配方式：运行 ``setupc.exe install``（不指定端口名），
        com0com 自动分配下一对可用端口，再通过 ``list`` 命令读取实际分配结果。
        """
        setupc = str(self.setupc_path)

        # 记录安装前的端口快照
        before = {p[0] for p in _list_port_pairs(self.setupc_path)}

        # 运行 setupc.exe install（无参数，由 com0com 自动分配端口对）
        exit_code = _run_elevated(setupc, "install", timeout=30)
        # exit=1 表示"需要重启"，重启驱动服务即可，不需要重启系统
        if exit_code not in (0, 1):
            raise RuntimeError(
                f"setupc.exe install 失败 (exit={exit_code})。\n"
                "请确认：1) com0com 驱动已正确安装  2) 以管理员身份运行本应用后重试。"
            )

        # 重启 com0com 驱动服务，使新端口立即生效（替代系统重启）
        if exit_code == 1:
            _restart_com0com_driver()

        # 读取安装后的端口列表，找出新增的端口对
        after = _list_port_pairs(self.setupc_path)
        new_ports = [(a, b) for a, b in after if a not in before]

        if new_ports:
            # com0com 输出格式：CNCBx 在前，COMx 在后
            left, right = new_ports[0]
            if left.startswith("COM"):
                port_name, peer_name = left, right
            else:
                port_name, peer_name = right, left
        else:
            # list 命令可能因权限问题无法读取，使用预测值
            port_name = _find_next_available_port(self.setupc_path)
            num = port_name.removeprefix("COM")
            peer_name = f"CNCB{num}"

        handle = VirtualPortHandle(
            display_name=port_name,
            system_name=port_name,
        )
        self._port_pairs[id(handle)] = (port_name, peer_name)
        return handle

    def close_port(self, handle: VirtualPortHandle) -> None:
        """移除虚拟串口端口对。"""
        pair = self._port_pairs.pop(id(handle), None)
        if pair is None:
            return
        port_name, peer_name = pair
        args = f"remove {port_name} {peer_name}"
        try:
            _run_elevated(str(self.setupc_path), args, timeout=10)
            _restart_com0com_driver()
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass
