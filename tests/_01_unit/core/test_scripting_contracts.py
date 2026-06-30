from modules.scripting.src.contract_scripting_protocol import (
    ScriptingAggregate,
    PsdInputPort,
    PsdReaderPort,
)


def test_contract_scripting_protocol_importable():
    assert ScriptingAggregate is not None
    assert PsdInputPort is not None
    assert PsdReaderPort is not None


def test_scripting_constants_importable():
    from modules.scripting.src.taxonomy_scripting_constant import (
        MIN_DURATION,
        MAX_DURATION,
        clamp_duration,
        is_background_layer,
        classify_aspect_ratio,
    )

    assert isinstance(MIN_DURATION, (int, float))
    assert isinstance(MAX_DURATION, (int, float))
    assert clamp_duration(MIN_DURATION - 1) == MIN_DURATION
    assert is_background_layer(0.9)
    assert classify_aspect_ratio(1920, 1080) == "normal"


def test_psd_reader_port_importable():
    from modules.scripting.src.contract_psd_reader_port import (
        PsdInputPort,
        PsdReaderPort,
    )

    assert PsdInputPort is not None
    assert PsdReaderPort is not None
