"""Regression tests for the diagnostic warnings in utility_psd_loader.

A corrupt PSD group can silently drop sub-layers when both ``composite()`` and
``topil()`` fail; a layer that produces no image after all fallbacks is
equally invisible.  Both paths now emit a ``_LOGGER.warning`` so the render
log names the dropped layer instead of showing a silently incomplete frame.
"""

from __future__ import annotations

import logging
from typing import Any

import pytest
from PIL import Image

from modules.compositor.src import utility_psd_loader
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME

# taxonomy_logging_constant attaches a NullHandler to the app logger and sets
# propagate=False at import time, so caplog (which hooks the root handler)
# never sees app log records.  This fixture re-arms propagation for the
# duration of each test so caplog can capture warnings again.


@pytest.fixture(autouse=True)
def _rearm_app_logger_propagation():
    app_logger = logging.getLogger(LOGGER_NAME)
    old_propagate = app_logger.propagate
    app_logger.propagate = True
    try:
        yield
    finally:
        app_logger.propagate = old_propagate


class _FailingSubLayer:
    """A psd-tools sub-layer whose composite() and topil() both raise."""

    def __init__(self, name: str = "corrupt-sub") -> None:
        self.name = name
        self.visible = True
        self.left = 0
        self.top = 0

    def is_group(self) -> bool:
        return False

    def composite(self) -> Any:
        raise RuntimeError("simulated composite failure")

    def topil(self) -> Any:
        raise RuntimeError("simulated topil failure")


class _FailingGroup:
    """A psd-tools group whose bbox is valid but whose sub-layers all fail."""

    bbox: tuple[int, int, int, int] = (0, 0, 10, 10)
    name: str = "failing-group"

    def is_group(self) -> bool:
        return True

    def descendants(self) -> Any:
        yield _FailingSubLayer()


class _NoImageLayer:
    """A psd-tools layer where every image-extraction path returns None."""

    name: str = "invisible-layer"
    visible: bool = True

    def is_group(self) -> bool:
        return False

    def composite(self) -> Any:
        return None

    def topil(self) -> Any:
        return None


def test_group_fallback_logs_warning_for_failed_sub_layer(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A sub-layer that fails both composite() and topil() is logged."""
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    result = utility_psd_loader._composite_group_fallback(_FailingGroup())  # type: ignore[attr-defined]

    # The group itself still returns an image (transparent 10x10), but the
    # dropped sub-layer must appear in the warning log.
    assert result is not None
    assert result.size == (10, 10)
    assert any(
        "corrupt-sub" in record.message and "failed to composite" in record.message
        for record in caplog.records
    )


def test_try_get_layer_image_logs_warning_when_all_fallbacks_fail(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A layer where composite() and topil() both return None is logged."""
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    result = utility_psd_loader._try_get_layer_image(_NoImageLayer())  # type: ignore[attr-defined]

    assert result is None
    assert any(
        "invisible-layer" in record.message
        and "produced no image" in record.message
        for record in caplog.records
    )


def test_group_fallback_succeeds_silently_when_sub_layers_composite(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """No warning is emitted when all sub-layers composite successfully."""
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)

    class _GoodSub:
        def __init__(self) -> None:
            self.name = "good-sub"
            self.visible = True
            self.left = 0
            self.top = 0

        def is_group(self) -> bool:
            return False

        def composite(self) -> Any:
            return Image.new("RGBA", (10, 10), (255, 0, 0, 255))

    class _GoodGroup:
        bbox: tuple[int, int, int, int] = (0, 0, 10, 10)
        name: str = "good-group"

        def is_group(self) -> bool:
            return True

        def descendants(self) -> Any:
            yield _GoodSub()

    result = utility_psd_loader._composite_group_fallback(_GoodGroup())  # type: ignore[attr-defined]
    assert result is not None
    assert not any(
        "failed to composite" in record.message for record in caplog.records
    )
