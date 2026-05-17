from comtocom.domain.models import HostServiceConfig, SerialSettings
from comtocom.network.host_server import HandshakeRequest, HostSessionPolicy


def test_policy_accepts_matching_serial_settings():
    policy = HostSessionPolicy(
        HostServiceConfig(
            name="主机",
            serial_port="COM3",
            listen_port=9000,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        )
    )

    accepted, reason = policy.validate(
        HandshakeRequest(baudrate=115200, data_bits=8, parity="N", stop_bits=1)
    )

    assert accepted is True
    assert reason == ""


def test_policy_rejects_mismatched_serial_settings():
    policy = HostSessionPolicy(
        HostServiceConfig(
            name="主机",
            serial_port="COM3",
            listen_port=9000,
            serial=SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1),
        )
    )

    accepted, reason = policy.validate(
        HandshakeRequest(baudrate=9600, data_bits=8, parity="N", stop_bits=1)
    )

    assert accepted is False
    assert reason == "串口参数不匹配"
