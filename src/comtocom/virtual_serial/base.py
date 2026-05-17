from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class VirtualPortHandle:
    display_name: str
    system_name: str
