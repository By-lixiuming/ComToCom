from pathlib import Path

from comtocom.config.store import JsonConfigStore
from comtocom.domain.models import ClientConnectionConfig, HostServiceConfig, SerialSettings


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

    assert saved.last_client_config is not None
    assert saved.last_client_config.host == "192.168.1.10"


def test_save_client_config_overwrites_last(tmp_path: Path):
    """连续保存两次客户端配置，后者覆盖前者。"""
    store = JsonConfigStore(tmp_path / "config.json")
    config_a = ClientConnectionConfig(
        name="A", host="10.0.0.1", port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyA", auto_assign_virtual_port=False,
        log_data=False, data_log_dir="",
    )
    config_b = ClientConnectionConfig(
        name="B", host="10.0.0.2", port=9001,
        serial=SerialSettings(baudrate=9600, data_bits=7, parity="E", stop_bits=1),
        virtual_port_name="ttyB", auto_assign_virtual_port=False,
        log_data=True, data_log_dir="/tmp/logs",
    )

    store.save_client_config(config_a)
    store.save_client_config(config_b)
    saved = store.load_all()

    assert saved.last_client_config is not None
    assert saved.last_client_config.host == "10.0.0.2"
    assert saved.last_client_config.name == "B"


def test_save_host_config_overwrites_last(tmp_path: Path):
    """连续保存两次主机配置，后者覆盖前者。"""
    store = JsonConfigStore(tmp_path / "config.json")
    config_a = HostServiceConfig(
        name="H1", serial_port="/dev/ttyUSB0", listen_port=9000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
    )
    config_b = HostServiceConfig(
        name="H2", serial_port="/dev/ttyUSB1", listen_port=9001,
        serial=SerialSettings(baudrate=9600, data_bits=8, parity="N", stop_bits=1),
    )

    store.save_host_config(config_a)
    store.save_host_config(config_b)
    saved = store.load_all()

    assert saved.last_host_config is not None
    assert saved.last_host_config.serial_port == "/dev/ttyUSB1"


def test_load_last_client_config_returns_none_when_empty(tmp_path: Path):
    """没有保存过配置时，load_last 返回 None。"""
    store = JsonConfigStore(tmp_path / "config.json")

    assert store.load_last_client_config() is None
    assert store.load_last_host_config() is None


def test_load_last_client_config_returns_saved_value(tmp_path: Path):
    """保存后 load_last 返回正确值。"""
    store = JsonConfigStore(tmp_path / "config.json")
    config = ClientConnectionConfig(
        name="X", host="192.168.1.1", port=8000,
        serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        virtual_port_name="ttyX", auto_assign_virtual_port=False,
        log_data=False, data_log_dir="",
    )
    store.save_client_config(config)

    result = store.load_last_client_config()

    assert result is not None
    assert result.host == "192.168.1.1"


def test_load_all_ignores_old_list_format(tmp_path: Path):
    """旧格式（含列表字段）配置文件加载时不报错，返回空默认值。"""
    config_path = tmp_path / "config.json"
    config_path.write_text(
        '{"host_configs": [], "client_configs": []}',
        encoding="utf-8",
    )
    store = JsonConfigStore(config_path)

    saved = store.load_all()

    assert saved.last_host_config is None
    assert saved.last_client_config is None
