from comtocom.virtual_serial.windows_com0com import build_setupc_install_command


def test_build_setupc_install_command_uses_preferred_name():
    command = build_setupc_install_command("COM9")
    assert "COM9" in command
    assert "install" in command
