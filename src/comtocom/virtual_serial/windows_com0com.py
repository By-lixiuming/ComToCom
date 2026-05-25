from __future__ import annotations


def build_setupc_install_command(preferred_name: str) -> list[str]:
    """构建 Windows 平台 setupc 虚拟串口安装命令。"""
    # 生成对端串口名称，例如 COM3 -> CNCB3
    peer_name = f"CNCB{preferred_name.removeprefix('COM')}"
    return [
        "setupc.exe",
        "install",
        preferred_name,
        peer_name,
        f"PortName={preferred_name}",
        f"PortName={peer_name}",
    ]
