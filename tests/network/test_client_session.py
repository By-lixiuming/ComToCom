from comtocom.domain.models import SerialSettings
from comtocom.network.client_session import ClientSessionState, HandshakePayload, build_handshake_payload


def test_build_handshake_payload_from_serial_settings():
    payload = build_handshake_payload(
        SerialSettings(baudrate=115200, data_bits=8, parity="N", stop_bits=1)
    )

    assert payload == HandshakePayload(baudrate=115200, data_bits=8, parity="N", stop_bits=1)


def test_client_session_state_transitions():
    state = ClientSessionState(status="idle", virtual_port_name="")

    next_state = state.connected("COM9")

    assert next_state.status == "connected"
    assert next_state.virtual_port_name == "COM9"
