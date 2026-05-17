from pathlib import Path

from comtocom.logging.service import LogService


def test_log_service_separates_runtime_and_data_logs(tmp_path: Path):
    service = LogService(runtime_log_path=tmp_path / "runtime.log", data_log_dir=tmp_path / "data", enable_data_log=True)

    service.write_runtime("服务启动")
    service.write_data("client_to_device", b"\x10\x11")

    assert (tmp_path / "runtime.log").read_text(encoding="utf-8").strip().endswith("服务启动")
    data_files = list((tmp_path / "data").glob("*.log"))
    assert len(data_files) == 1
