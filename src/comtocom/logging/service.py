from __future__ import annotations

from datetime import datetime
from pathlib import Path


class LogService:
    def __init__(self, runtime_log_path: Path, data_log_dir: Path, enable_data_log: bool) -> None:
        self.runtime_log_path = runtime_log_path
        self.data_log_dir = data_log_dir
        self.enable_data_log = enable_data_log

    def write_runtime(self, message: str) -> None:
        self.runtime_log_path.parent.mkdir(parents=True, exist_ok=True)
        line = f"{datetime.now().isoformat()} {message}\n"
        content = self.runtime_log_path.read_text(encoding="utf-8") if self.runtime_log_path.exists() else ""
        self.runtime_log_path.write_text(content + line, encoding="utf-8")

    def write_data(self, direction: str, payload: bytes) -> None:
        if not self.enable_data_log:
            return
        self.data_log_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_log_dir / f"{datetime.now().date().isoformat()}.log"
        line = f"{datetime.now().isoformat()} {direction} {payload.hex()}\n"
        content = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(content + line, encoding="utf-8")
