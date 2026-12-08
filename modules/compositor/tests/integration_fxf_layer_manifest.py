"""PR5 end-to-end FX-layer manifest verification on the Hodie1 fixture.

Drives ``fixtures/Hodie1-refinedv3.psd`` through the only Scripting main-stream
pipeline (``ScriptingContainer`` -> ``capabilities_psdtools_adapter`` ->
``capabilities_layer_classifier`` -> ``capabilities_timeline_calculator`` ->
``capabilities_scripting_manifest_writer``) and asserts the FX-layer manifest
contract that PR1-PR4 established:

- every ``[FX]n`` layer is static (``animation_type == "none"``) with a
  full-timeline ``visible_range`` and a closed-set ``blend_mode``;
- the non-FX "element" layers still classify as ``brush`` / ``drag``.

The fixture is a 430MB PSD (the tracked repo fixtures are <=8MB), so it is not
committed: the suite must pass on a fresh clone, which is why both tests carry
a module-level ``skipif`` guard (the renderer's
``regression_renderer_golden_frame_pixel_diff.py`` is the precedent).
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Mapping
from pathlib import Path

import pytest

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from modules.shared.src.common.utility_common_layer_name import is_fx_layer

_REPO_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE_PSD = _REPO_ROOT / "fixtures" / "Hodie1-refinedv3.psd"

# Closed set of BlendMode.value strings that the shared taxonomy emits. Every
# manifest blend_mode is one of these (unknown PSD tags degrade to "normal").
_BLEND_MODE_VALUES: frozenset[str] = frozenset(
    {
        "normal",
        "dissolve",
        "darken",
        "multiply",
        "color_burn",
        "linear_burn",
        "lighten",
        "screen",
        "color_dodge",
        "linear_dodge",
        "overlay",
        "soft_light",
        "hard_light",
        "vivid_light",
        "difference",
        "exclusion",
        "hue",
        "saturation",
        "color",
        "luminosity",
    }
)

# Non-FX motion categories the PR1/PR2 classifier emits for element layers.
_ELEMENT_ANIMATION_TYPES: frozenset[str] = frozenset({"brush", "drag"})

pytestmark = pytest.mark.skipif(
    not _FIXTURE_PSD.is_file(), reason="Hodie1 fixture not present"
)


def _build_manifest_payload() -> Mapping[str, object]:
    """Run the full Scripting pipeline over the fixture and read back JSON."""
    container = ScriptingContainer()
    with tempfile.TemporaryDirectory() as directory:
        path = container.orchestrator.orchestrate(
            PsdFilePathVO(value=str(_FIXTURE_PSD)),
            output_path=ManifestPathVO(
                value=str(Path(directory) / "manifest.json")
            ),
        )
        return json.loads(Path(path.value).read_text(encoding="utf-8"))


def _layers(payload: Mapping[str, object]) -> list[Mapping[str, object]]:
    return list(payload["layers"])


def _fx_layers(payload: Mapping[str, object]) -> list[Mapping[str, object]]:
    return [layer for layer in _layers(payload) if is_fx_layer(str(layer["name"]))]


def _element_layers(payload: Mapping[str, object]) -> list[Mapping[str, object]]:
    return [
        layer for layer in _layers(payload) if not is_fx_layer(str(layer["name"]))
    ]


def test_fx_layers_are_static_full_range_closed_blend() -> None:
    """Every [FX]n layer is static, full-range, and carries a closed-set blend."""
    payload = _build_manifest_payload()
    total_frames = int(payload["total_frames"])
    fx = _fx_layers(payload)

    # The probe established this PSD has six FX layers ([FX]1..[FX]6).
    assert len(fx) == 6, f"expected 6 FX layers, got {len(fx)}: {[l['name'] for l in fx]}"

    for layer in fx:
        name = str(layer["name"])
        assert is_fx_layer(name), name
        assert layer["animation_type"] == "none", f"{name} is not static"
        # Static layers span the whole timeline (manifest writer's _static_window).
        assert layer["visible_range"] == [0, total_frames], (
            f"{name} visible_range {layer['visible_range']} != full [0, {total_frames}]"
        )
        assert layer["blend_mode"] in _BLEND_MODE_VALUES, (
            f"{name} blend_mode {layer['blend_mode']!r} not in the closed set"
        )
        # PR5 plan doc claims [FX]6 carries a non-trivial mask_texture_path,
        # but the actual PSD shows has_real() == False on every [FX]n mask, so
        # no FX layer emits a marker. Assert the reality: all are None.
        assert layer["mask_texture_path"] is None, (
            f"{name} unexpectedly carries mask {layer['mask_texture_path']!r}; "
            "the plan-doc claim that [FX]6 carries a .png mask is false for this PSD"
        )


def test_element_layers_still_classify_as_brush_or_drag() -> None:
    """Regression guard: the 13 non-FX element layers classify as brush/drag.

    The plan doc says all 13 element layers classify as ``brush``/``drag``.
    The actual data refines that: the bottom z-layer (``grunge copy 3``, the
    background) classifies as the static ``none`` (z=bottom -> BACKGROUND),
    so 12 of the 13 are motion layers and 1 is the static background. The
    regression claim that holds is that no non-FX layer degrades into a
    brush/drag *mismatch*: every motion element still emits ``brush`` or
    ``drag``, and the single static background emits ``none``.
    """
    payload = _build_manifest_payload()
    elements = _element_layers(payload)

    # The plan doc's "13 element layers" matches the observed count: 19 total
    # top-level layers minus 6 FX layers.
    assert len(elements) == 13, (
        f"expected 13 element layers, got {len(elements)}: "
        f"{[l['name'] for l in elements]}"
    )
    # Exactly one non-FX layer is static: the bottom z-layer (background).
    static = [l for l in elements if l["animation_type"] == "none"]
    motion = [l for l in elements if l["animation_type"] in _ELEMENT_ANIMATION_TYPES]
    assert len(static) == 1, (
        f"expected exactly one static background element, got {len(static)}: "
        f"{[l['name'] for l in static]}"
    )
    assert static[0]["name"] == "grunge copy 3", (
        f"expected the bottom background to be the static element, got {static[0]['name']!r}"
    )
    assert len(motion) == 12, (
        f"expected 12 brush/drag element layers, got {len(motion)}: "
        f"{[l['name'] for l in motion]}"
    )
    # No element layer may fall outside the known classification set.
    for layer in elements:
        assert layer["animation_type"] in _ELEMENT_ANIMATION_TYPES | {"none"}, (
            f"{layer['name']} classified {layer['animation_type']!r}, "
            f"expected one of {sorted(_ELEMENT_ANIMATION_TYPES)} or 'none'"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
