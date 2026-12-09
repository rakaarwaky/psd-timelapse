"""Cursor debug preparation must not build (and discard) mockup plane assets.

``run_cursor`` renders only cursor/brush overlays: it never draws a design
plane, so mapping every manifest layer — which converts and WRITES a base
texture PNG per layer — was pure waste the cursor frames then discarded.
The shared preparation path now takes ``map_base_layers`` so the cursor
variant skips the mapping while the mockup variant keeps it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

from PIL import Image

from modules.debug.src.capabilities_debug_composition import (
    DebugAggregateImpl,
)
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO


def _write_manifest(payload: dict[str, Any]):
    def _orchestrate(*args: Any, **kwargs: Any) -> None:
        target = kwargs.get("output_path")
        if target is None and args:
            target = args[-1]
        Path(target.value).write_text(json.dumps(payload), encoding="utf-8")

    return _orchestrate


def _aggregate(tmp_path: Path) -> DebugAggregateImpl:
    scripting = MagicMock()
    scripting.orchestrate.side_effect = _write_manifest(
        {"layers": [], "total_frames": 10}
    )
    animator = MagicMock()
    animator.orchestrate.side_effect = _write_manifest(
        {"layers": {}, "total_frames": 10, "fps": 30.0}
    )
    design_mockup = MagicMock()
    design_mockup.adaptive_safe_zone_transform.return_value = MagicMock()
    interaction_ui = MagicMock()
    interaction_ui.generate_interaction_ui.return_value = InteractionSpriteVO()
    return DebugAggregateImpl(
        scripting=scripting,
        animator=animator,
        design_mockup=design_mockup,
        photoshop_ui=MagicMock(),
        interaction_ui=interaction_ui,
        debug_inspection=MagicMock(),
    )


def _fake_psd_layers(monkeypatch) -> None:
    from modules.debug.src import capabilities_debug_composition

    monkeypatch.setattr(
        capabilities_debug_composition,
        "load_psd_root_layers",
        lambda psd_path: {
            "layer_0_0": (
                (0, 0, 400, 500),
                Image.new("RGBA", (400, 500), (120, 120, 120, 255)),
            )
        },
    )


def test_run_cursor_never_maps_base_layers(tmp_path, monkeypatch) -> None:
    """The cursor path must not pay for plane textures it discards."""
    aggregate = _aggregate(tmp_path)
    _fake_psd_layers(monkeypatch)
    psd_path = tmp_path / "doc.psd"
    psd_path.write_bytes(b"not-really-a-psd")

    exit_code = aggregate.run_cursor(
        file_path=PsdFilePathVO(value=str(psd_path)),
        frame_index=0,
        output_dir=FilePath(value=str(tmp_path / "cursor-out")),
    )

    assert exit_code == 0
    aggregate._design_mockup.map_layers.assert_not_called()
    aggregate._design_mockup.generate_design_mockup.assert_not_called()
    # The mockup-specific mapping is skipped, but the shared scene geometry
    # (needed to project the cursor) is still prepared.
    aggregate._design_mockup.adaptive_safe_zone_transform.assert_called_once()
    # No base texture PNG was written for a plane no cursor frame reads.
    assert not list((tmp_path / "cursor-out" / "textures").glob("*.png"))


def test_build_assets_maps_layers_by_default(tmp_path, monkeypatch) -> None:
    """The mockup debug path keeps its base-plane mapping."""
    aggregate = _aggregate(tmp_path)
    _fake_psd_layers(monkeypatch)
    psd_path = tmp_path / "doc.psd"
    psd_path.write_bytes(b"not-really-a-psd")
    out_dir = tmp_path / "mockup-out"
    out_dir.mkdir()

    assets = aggregate._build_assets(
        psd_path, out_dir, PsdFilePathVO(value=str(psd_path))
    )

    aggregate._design_mockup.map_layers.assert_called_once()
    assert assets.base_layers is not None


def test_build_assets_can_skip_mapping_explicitly(tmp_path, monkeypatch) -> None:
    """``map_base_layers=False`` is the cursor variant's opt-out."""
    aggregate = _aggregate(tmp_path)
    _fake_psd_layers(monkeypatch)
    psd_path = tmp_path / "doc.psd"
    psd_path.write_bytes(b"not-really-a-psd")
    out_dir = tmp_path / "cursor-out2"
    out_dir.mkdir()

    assets = aggregate._build_assets(
        psd_path, out_dir, PsdFilePathVO(value=str(psd_path)), map_base_layers=False
    )

    aggregate._design_mockup.map_layers.assert_not_called()
    assert assets.base_layers is None
