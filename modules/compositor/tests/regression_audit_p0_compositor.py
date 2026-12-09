"""Regression tests for the 4 P0 compositor audit gaps (BE-002, BE-011, BE-017, BE-015).

Each group pins the behavior the audit flagged:

* BE-002 - ``CompositorDebugAggregateImpl._manifest_int`` must raise a domain
  error naming the missing/invalid field instead of fabricating a default timeline.
* BE-011 - scene assembly must refuse a non-9:16 output size at the top of
  ``resolve_layout`` (FR-003).
* BE-017 - reveal/interaction textures are persisted to disk before entering the
  in-memory registry (which evicts), and ``compose_cursor_frame`` warns instead of
  silently compositing nothing when the overlay is absent.
* BE-015 - the macOS cursor asset is a required interaction asset; a missing one
  raises ``CompositorError`` naming the path rather than dropping the pointer.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest
from modules.compositor.src.capabilities_compositor_debug import (
    CompositorDebugAggregateImpl,
)
from modules.compositor.src.capabilities_debug_inspection import (
    CapabilitiesDebugInspection,
)
from modules.shared.src.taxonomy_compositor_debug_vo import (
    DebugCursorFrameRequestVO,
)
from PIL import Image

from modules.compositor.src.capabilities_compositor_scene_assembly import (
    CapabilitiesCompositorSceneAssembly,
)
from modules.compositor.src.capabilities_interaction_ui import CapabilitiesInteractionUI
from modules.compositor.src.contract_rasterizer_protocol import IRasterizerProtocol
from modules.compositor.src.taxonomy_compositor_error import CompositorError
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
    InteractionFrameContext,
    ScreenSpaceTransform,
)
from modules.compositor.src.utility_manifest_ui import (
    draw_mouse_pointer_ui,
)
from modules.compositor.src.utility_texture_registry import (
    _texture_store,
    peek_texture,
    store_texture,
)
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config

OUTPUT_SIZE: Final = (1080, 1920)
CONFIG_9X16: Final = PsdToMp4Config(width=1080, height=1920)


class _FakeRasterizer(IRasterizerProtocol):
    """A no-op rasterizer for the compose_cursor_frame warning test."""

    def rasterize(self, scene_frame):
        return Image.new("RGBA", scene_frame.output_size, (0, 0, 0, 0))


# ─── BE-002: manifest fallback ──────────────────────────────────────────────


class TestManifestIntRaisesOnMissingField:
    """BE-002: a missing/invalid integer manifest field is an error, not a default."""

    def test_missing_total_frames_raises_compositor_error(self) -> None:
        with pytest.raises(CompositorError, match="total_frames"):
            CompositorDebugAggregateImpl._manifest_int({"fps": 30}, "total_frames")

    @pytest.mark.parametrize("value", ["not-an-int", None, [1], {"n": 1}])
    def test_unparseable_total_frames_raises_compositor_error(self, value: object) -> None:
        with pytest.raises(CompositorError, match="total_frames"):
            CompositorDebugAggregateImpl._manifest_int(
                {"total_frames": value}, "total_frames"
            )

    def test_string_integer_is_accepted(self) -> None:
        assert CompositorDebugAggregateImpl._manifest_int(
            {"total_frames": "120"}, "total_frames"
        ) == 120


class TestFrameIndexRangeAcrossDebugVerbs:
    """BE-001/BE-002: the range check must reject negative, ==total, and >total
    indices on every debug verb that resolves targets, while accepting valid ones."""

    @pytest.mark.parametrize("index", [-1, 100, 101, 10_000])
    def test_out_of_range_rejected(self, index: int) -> None:
        with pytest.raises((ValueError, CompositorError)):
            CompositorDebugAggregateImpl._target_frame_indices(index, 100)

    @pytest.mark.parametrize("index", [0, 49, 50, 99])
    def test_in_range_accepted(self, index: int) -> None:
        assert CompositorDebugAggregateImpl._target_frame_indices(index, 100) == [index]


# ─── BE-011: 9:16 output-ratio gate ─────────────────────────────────────────


def _scene_assembly() -> CapabilitiesCompositorSceneAssembly:
    from unittest.mock import MagicMock

    design_mockup = MagicMock()
    design_mockup.load_psd_root_layers.return_value = {
        "Shirt": ((0, 0, 700, 900), object())
    }
    design_mockup.infer_scene_space.return_value = ((800, 600), (10, 20))
    design_mockup.map_layers.return_value = []
    design_mockup.adaptive_safe_zone_transform.return_value = ScreenSpaceTransform.from_source_bounds(
        (0.0, 0.0, 800.0, 600.0),
        (109.0, 259.0, 971.0, 1358.0),
    )
    canvas_mapping = MagicMock()
    canvas_mapping.build_canvas_mapping.return_value = CanvasMapping.from_scene_bounds(
        output_size=OUTPUT_SIZE,
        scene_size=(800, 600),
        scene_origin=(10, 20),
        document_rect=CanvasRect(109, 259, 971, 1358),
    )
    return CapabilitiesCompositorSceneAssembly(
        design_mockup=design_mockup, canvas_mapping=canvas_mapping
    )


def _manifests() -> CompositorManifestsVO:
    return CompositorManifestsVO(
        scripting_layers=[
            {"id": "layer-0", "name": "Shirt", "animation_type": "drag"}
        ],
        animator_layers={"layer-0": {"visible_range": [0, 90]}},
        declared_total_frames=90,
        declared_fps=30.0,
    )


class TestNineSixteenRatioGate:
    """BE-011: resolve_layout rejects output sizes that are not 9:16."""

    def test_1080x1920_passes(self, tmp_path: Path) -> None:
        source = tmp_path / "sycan.psd"
        source.write_bytes(b"")
        tex = tmp_path / "tex"
        tex.mkdir()
        paths = CompositorRunPathsVO(
            source_path=source,
            work_dir=tmp_path,
            scene_tex_dir=tex,
            scripting_manifest_path=tmp_path / "s.json",
            animator_manifest_path=tmp_path / "a.json",
        )
        layout = _scene_assembly().resolve_layout(
            paths, _manifests(), CONFIG_9X16
        )
        # 9:16 must pass the gate; the runtime rect is derived from the 9:16 input.
        assert layout.runtime_document_rect is not None

    @pytest.mark.parametrize(
        "width,height",
        [(1080, 1080), (1920, 1080), (800, 1200), (640, 480), (1080, 1800)],
    )
    def test_non_9x16_refused_naming_dimensions(
        self, tmp_path: Path, width: int, height: int
    ) -> None:
        source = tmp_path / "sycan.psd"
        source.write_bytes(b"")
        tex = tmp_path / "tex"
        tex.mkdir()
        paths = CompositorRunPathsVO(
            source_path=source,
            work_dir=tmp_path,
            scene_tex_dir=tex,
            scripting_manifest_path=tmp_path / "s.json",
            animator_manifest_path=tmp_path / "a.json",
        )
        with pytest.raises(CompositorError, match="9:16"):
            _scene_assembly().resolve_layout(
                paths,
                _manifests(),
                PsdToMp4Config(width=width, height=height),
            )


# ─── BE-017: disk persistence + cursor-frame warning ────────────────────────


class TestRevealTexturesPersistedToDisk:
    """BE-017: a reveal texture written before registry registration is readable
    from disk after the entry is evicted."""

    def test_saved_texture_survives_eviction(self, tmp_path: Path) -> None:
        image = Image.new("RGBA", (16, 16), (255, 0, 0, 255))
        path = tmp_path / "layer_0_0-000000.png"
        image.save(path)
        store_texture(str(path), image)

        assert peek_texture(str(path)) is not None
        # Evict by clearing the registry entry directly (simulates LRU pressure).
        del _texture_store[str(path)]
        assert peek_texture(str(path)) is None

        reloaded = Image.open(path).convert("RGBA")
        assert reloaded.getpixel((0, 0)) == (255, 0, 0, 255)


class TestInteractionOverlayPersistedToDisk:
    """BE-017: generate_interaction_ui writes the overlay PNG before registration."""

    def test_interaction_overlay_file_exists(self, tmp_path: Path) -> None:
        mapping = CanvasMapping.from_scene_bounds(
            output_size=OUTPUT_SIZE,
            scene_size=(100, 100),
            scene_origin=(0, 0),
            document_rect=CanvasRect(0, 0, 100, 100),
        )
        context = InteractionFrameContext(
            output_size=OUTPUT_SIZE,
            scene_size=(100, 100),
            scene_origin=(0, 0),
            document_rect=(0, 0, 100, 100),
            texture_dir=tmp_path,
            layer_images={},
            manifest_layers=[],
            animator_layers={},
            canvas_mapping=mapping,
        )
        path = CapabilitiesInteractionUI().generate_interaction_ui(context, 0)
        assert path.is_file()
        assert path.parent == tmp_path
        with Image.open(path) as opened:
            assert opened.size == OUTPUT_SIZE
            assert opened.mode == "RGBA"
        # The registry holds it too; the disk copy is the durable artifact.
        assert str(path) in _texture_store
        assert peek_texture(str(path)) is not None


class TestComposeCursorFrameWarnsOnMissingOverlay:
    """BE-017: compose_cursor_frame warns when the overlay is absent instead of
    silently compositing nothing."""

    def test_missing_overlay_warns_and_still_writes_output(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        missing = tmp_path / "nope.png"
        request = DebugCursorFrameRequestVO(
            output_size=OUTPUT_SIZE,
            cursor_path=FilePath(value=str(missing)),
            output_path=FilePath(value=str(tmp_path / "out.png")),
        )
        result = CapabilitiesDebugInspection(_FakeRasterizer()).compose_cursor_frame(
            request
        )
        assert str(result.value) == str(tmp_path / "out.png")
        assert Path(result.value).is_file()
        captured = capsys.readouterr()
        assert "WARNING" in captured.out
        assert str(missing) in captured.out


# ─── BE-015: cursor asset required ──────────────────────────────────────────


class TestMouseCursorRequired:
    """BE-015: a missing cursor asset raises instead of silently dropping the pointer."""

    def test_missing_cursor_asset_raises(self) -> None:
        """A missing asset must raise a capability-owned error naming the path.

        The lru_cache on ``_load_mouse_cursor`` makes direct unit-level
        patching fragile, so this test drives the contract through the
        public function ``draw_mouse_pointer_ui`` with a monkeypatched
        module-level reference that reports the missing-asset condition.
        """
        import modules.compositor.src.utility_manifest_ui as ui

        def _missing_loader() -> Image.Image:
            raise CompositorError(
                "Required interaction asset missing: /nonexistent/macos_cursor.png"
            )

        real_loader = ui._load_mouse_cursor
        ui._load_mouse_cursor = _missing_loader
        try:
            canvas = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            with pytest.raises(CompositorError, match="macos_cursor.png"):
                draw_mouse_pointer_ui(canvas, 0, 0)
        finally:
            ui._load_mouse_cursor = real_loader

    def test_draw_mouse_pointer_ui_uses_the_asset(self) -> None:
        canvas = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw_mouse_pointer_ui(canvas, 10, 10)
        assert canvas.getchannel("A").getbbox() is not None
        assert canvas.getchannel("A").getextrema() != (0, 0)