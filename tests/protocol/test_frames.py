from comtocom.protocol.frames import ControlFrame, DataFrame, decode_frame, encode_frame


def test_encode_and_decode_control_frame_roundtrip():
    frame = ControlFrame(command="handshake", payload={"baudrate": 115200, "parity": "N"})
    encoded = encode_frame(frame)

    decoded = decode_frame(encoded)

    assert decoded == frame


def test_encode_and_decode_data_frame_roundtrip():
    frame = DataFrame(direction="device_to_client", payload=b"\x01\x02")
    encoded = encode_frame(frame)

    decoded = decode_frame(encoded)

    assert decoded == frame
