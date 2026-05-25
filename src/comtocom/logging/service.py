from __future__ import annotations

from datetime import datetime
from pathlib import Path


class LogService:
    def __init__(self, runtime_log_path: Path, data_log_dir: Path, enable_data_log: bool) -> None:
        """初始化日志服务，设置运行日志路径、数据日志目录及其启用标志。"""
        self.runtime_log_path = runtime_log_path
        self.data_log_dir = data_log_dir
        self.enable_data_log = enable_data_log

    def write_runtime(self, message: str) -> None:
        """写入运行日志，包含时间戳。"""
        self.runtime_log_path.parent.mkdir(parents=True, exist_ok=True)
        line = f"{datetime.now().isoformat()} {message}\n"
        # 若日志文件已存在则读取现有内容，否则从空字符串开始
        content = self.runtime_log_path.read_text(encoding="utf-8") if self.runtime_log_path.exists() else ""
        self.runtime_log_path.write_text(content + line, encoding="utf-8")

    def write_data(self, direction: str, payload: bytes) -> None:
        """写入数据日志（十六进制格式），若未启用数据日志则直接返回。"""
        # 若未启用数据日志，直接跳过
        if not self.enable_data_log:
            return
        self.data_log_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_log_dir / f"{datetime.now().date().isoformat()}.log"
        line = f"{datetime.now().isoformat()} {direction} {payload.hex()}\n"
        content = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(content + line, encoding="utf-8")
