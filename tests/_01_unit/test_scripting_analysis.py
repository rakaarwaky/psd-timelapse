from types import SimpleNamespace

from modules.scripting.src.capabilities_layer_analysis import validate_psd_layers
from modules.scripting.src.capabilities_layer_analyzer import analyze_layer


def _fake_layer(name="Layer 1", width=100, height=100, z_value=0):
    return SimpleNamespace(
        id=f"{name.lower()}_id",
        name=name,
        bounds=SimpleNamespace(width=width, height=height),
        z_index=SimpleNamespace(value=z_value),
    )


def test_validate_psd_layers_empty_returns_empty():
    result = validate_psd_layers([])
    assert result == []


def test_validate_psd_layers_removes_none():
    layers = [_fake_layer("a"), None, _fake_layer("b")]
    result = validate_psd_layers(layers)
    assert len(result) == 2
    assert all(layer is not None for layer in result)


def test_analyze_layer_returns_metrics():
    layer = _fake_layer("bg", width=1920, height=1080, z_value=0)
    analysis = analyze_layer(layer, canvas_width=1920, canvas_height=1080)
    assert round(analysis.area_ratio, 4) == 1.0
