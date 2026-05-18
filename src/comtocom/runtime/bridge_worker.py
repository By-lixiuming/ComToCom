from __future__ import annotations

from comtocom.protocol.frames import DataFrame


def bridge_network_to_serial(frame: DataFrame, serial_port) -> int:
    return serial_port.write(frame.payload)
