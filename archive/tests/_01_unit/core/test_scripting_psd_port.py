from modules.scripting.src.contract_psd_reader_protocol import PsdInputPort, PsdReaderPort


def test_psd_input_port_protocol_has_load_and_info():
    assert hasattr(PsdInputPort, "load_psd")
    assert hasattr(PsdInputPort, "get_psd_info")


def test_psd_reader_port_protocol_has_layer_access():
    assert hasattr(PsdReaderPort, "open")
    assert hasattr(PsdReaderPort, "get_layers")
    assert hasattr(PsdReaderPort, "extract_layer_image")
