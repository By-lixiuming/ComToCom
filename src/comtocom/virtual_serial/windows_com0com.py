from __future__ import annotations


def build_setupc_install_command(preferred_name: str) -> list[str]:
    peer_name = f"CNCB{preferred_name.removeprefix('COM')}"
    return [
        "setupc.exe",
        "install",
        preferred_name,
        peer_name,
        f"PortName={preferred_name}",
        f"PortName={peer_name}",
    ]
