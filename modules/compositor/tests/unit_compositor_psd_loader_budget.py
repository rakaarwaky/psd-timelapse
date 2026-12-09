"""Decoded-layer budget for PSD root extraction.

Scene preparation decodes and retains every visible root raster at once, so
memory scales with the sum of layer pixel areas rather than the compressed
file size. The loader must reject an over-budget document with an actionable
domain error — before compositing the layer that trips the estimate, and
again against the actual converted sizes — instead of letting the process die
mid-render.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from modules.compositor.src import utility_psd_loader
from modules.compositor.src.utility_psd_loader import (
    _generate_layer_id,
    load_psd_root_layers,
)
from modules.shared.src.taxonomy_compositor_error import PsdExtractionBudgetError
from modules.shared.src.taxonomy_compositor_vo import RootLayerRecord


class _FakeLayer:
    """Minimal psd-tools root layer: visible, bounded, compositable."""

    def __init__(
        self,
        name: str,
        bbox: tuple[int, int, int, int],
        pixels: tuple[int, int] | None = None,
        layer_id: int | None = None,
    ) -> None:
        self.name = name
        self.left, self.top, self.right, self.bottom = bbox
        self._pixels = pixels
        self.layer_id = layer_id
        self.composite_calls = 0

    def is_visible(self) -> bool:
        return True

    def composite(self) -> Any:
        self.composite_calls += 1
        if self._pixels is None:
            raise AssertionError("composite() must not run for an over-budget layer")
        return Image.new("RGBA", self._pixels, (10, 20, 30, 255))


def _loader(monkeypatch: pytest.MonkeyPatch, layers: list[_FakeLayer]) -> None:
    """Replace psd-tools' PSDImage with a fixed sequence of fake root layers."""
    monkeypatch.setattr(
        utility_psd_loader,
        "PSDImage",
        type("PSD", (), {"open": staticmethod(lambda path: list(layers))}),
    )


def test_layers_within_the_budget_extract_normally(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    layers = [
        _FakeLayer("back", (0, 0, 100, 100), pixels=(100, 100), layer_id=1),
        _FakeLayer("front", (50, 0, 150, 80), pixels=(100, 80), layer_id=2),
    ]
    layers[0].layer_id = 10
    layers[1].layer_id = 11
    _loader(monkeypatch, layers)

    extracted = load_psd_root_layers(Path("any.psd"))

    assert set(extracted) == {"layer_10", "layer_11"}
    back = extracted["layer_10"]
    front = extracted["layer_11"]
    assert back[0] == (0, 0, 100, 100)
    assert front[1].image.size == (100, 80)


def test_bbox_estimate_rejects_before_compositing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The estimate check runs before decode: no pixels are materialized."""
    big = _FakeLayer("huge", (0, 0, 400, 400))  # pixels=None -> composite() raises
    layers = [big]
    _loader(monkeypatch, layers)

    with pytest.raises(PsdExtractionBudgetError) as excinfo:
        load_psd_root_layers(Path("huge.psd"), max_bytes=10_000)

    message = str(excinfo.value)
    assert "huge.psd" in message
    assert "'huge'" in message
    assert "PSD_EXTRACTION_MAX_BYTES" in message
    assert big.composite_calls == 0


def test_decoded_sizes_recheck_catches_an_undershot_bbox(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A raster larger than its bounding box is caught at the retention check."""
    sneaky = _FakeLayer(
        "sneaky", (0, 0, 4, 4), pixels=(400, 400)
    )  # 4x4 bbox, 400x400 px
    _loader(monkeypatch, [sneaky])

    with pytest.raises(PsdExtractionBudgetError, match="decoded bytes"):
        load_psd_root_layers(Path("sneaky.psd"), max_bytes=10_000)


def test_invisible_layers_cost_nothing_toward_the_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _Invisible(_FakeLayer):
        def is_visible(self) -> bool:
            return False

    layers = [
        _Invisible("hidden", (0, 0, 4000, 4000), pixels=(4000, 4000), layer_id=1),
        _FakeLayer("shown", (0, 0, 10, 10), pixels=(10, 10), layer_id=2),
    ]
    layers[0].layer_id = 7
    layers[1].layer_id = 9
    _loader(monkeypatch, layers)

    extracted = load_psd_root_layers(Path("mixed.psd"), max_bytes=10_000)

    # Both layers are keyed by stable layer_id; the invisible one is still
    # present but flagged, and costs nothing toward the budget.
    assert set(extracted) == {"layer_7", "layer_9"}
    assert isinstance(extracted["layer_7"][1], RootLayerRecord)
    assert extracted["layer_7"][1].is_visible is False
    assert extracted["layer_9"][1].is_visible is True


def test_default_budget_is_the_run_memory_limit() -> None:
    from modules.shared.src.taxonomy_compositor_constant import (
        DEFAULT_MEMORY_LIMIT_MB,
        PSD_EXTRACTION_MAX_BYTES,
    )

    assert PSD_EXTRACTION_MAX_BYTES == DEFAULT_MEMORY_LIMIT_MB * 1024 * 1024


def test_error_is_a_compositor_domain_error() -> None:
    from modules.shared.src.taxonomy_compositor_error import CompositorError

    assert issubclass(PsdExtractionBudgetError, CompositorError)
    assert issubclass(PsdExtractionBudgetError, MemoryError)


@pytest.mark.skipif(
    not Path("fixtures/sycan-front-shirt.psd").exists(),
    reason="repository fixture PSD not present",
)
def test_repository_fixture_fits_the_default_budget() -> None:
    """The shipped fixture must stay well inside the default scene budget."""
    extracted = load_psd_root_layers(Path("fixtures/sycan-front-shirt.psd"))

    assert extracted
    total = sum(
        record.image.width * record.image.height * 4
        for _, record in extracted.values()
        if isinstance(record, RootLayerRecord) and record.is_visible
    )
    from modules.shared.src.taxonomy_compositor_constant import (
        PSD_EXTRACTION_MAX_BYTES,
    )

    assert total <= PSD_EXTRACTION_MAX_BYTES
