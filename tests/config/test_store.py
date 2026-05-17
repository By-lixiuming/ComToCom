from pathlib import Path

from comtocom.config.store import JsonConfigStore
from comtocom.domain.models import ClientConnectionConfig, SerialSettings


def test_store_saves_multiple_client_configs(tmp_path: Path):
    store = JsonConfigStore(tmp_path / "config.json")
    config = ClientConnectionConfig(
        name="设备 A",
        host="192.168.1.10",
        port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="COM9",
        auto_assign_virtual_port=False,
        log_data=False,
        data_log_dir="",
    )

    store.save_client_config(config)
    saved = store.load_all()

    assert len(saved.client_configs) == 1
    assert saved.client_configs[0].host == "192.168.1.10"
