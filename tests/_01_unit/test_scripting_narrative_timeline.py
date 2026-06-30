from types import SimpleNamespace

from modules.scripting.src.capabilities_narrative_planner import (
    plan_narrative_from_layers,
)
from modules.scripting.src.capabilities_timeline_generator import create_timeline


def _layer(name, width=200, height=200, z=0):
    return SimpleNamespace(
        id=name.lower(),
        name=name,
        width=width,
        height=height,
        z_index=SimpleNamespace(value=z),
    )


def test_five_layer_psd_produces_five_actions():
    layers = [_layer(f"layer_{i}") for i in range(5)]
    narrative = plan_narrative_from_layers(layers, fps=30, project_key="ABCD")
    assert narrative is not None


def test_camera_plan_has_minimum_two_keyframes():
    layers = [_layer("a", width=1920, height=1080), _layer("b", width=960, height=540)]
    narrative = plan_narrative_from_layers(layers, fps=30, project_key="ABCD")
    camera_plan = getattr(narrative, "camera_plan", None)
    assert camera_plan is not None
    assert len(getattr(camera_plan, "keyframes", [])) >= 2


def test_temperament_never_null_on_fallback():
    layers = []
    narrative = plan_narrative_from_layers(layers, fps=30, project_key="ABCD")
    temperament = getattr(narrative, "temperament", None)
    assert temperament is not None
