"""R-02 (WP-10.5): the FFmpeg encode deadline honours PSD_TL_ENCODE_TIMEOUT."""

import importlib
import os
from collections.abc import Iterator
from typing import Any

import pytest

MODULE = "modules.shared.src.renderer.taxonomy_renderer_constant"


def _reload() -> Any:
    return importlib.reload(importlib.import_module(MODULE))


@pytest.fixture
def restore_after() -> Iterator[None]:
    """Reload the constant module with a clean env after the test."""
    yield
    os.environ.pop("PSD_TL_ENCODE_TIMEOUT", None)
    _reload()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(None, 300), ("90", 90), ("5", 30), ("not-a-number", 300), ("-20", 30)],
)
def test_encode_timeout_resolution(
    raw: str | None,
    expected: int,
    monkeypatch: pytest.MonkeyPatch,
    restore_after: None,
) -> None:
    if raw is None:
        monkeypatch.delenv("PSD_TL_ENCODE_TIMEOUT", raising=False)
    else:
        monkeypatch.setenv("PSD_TL_ENCODE_TIMEOUT", raw)
    assert _reload().ENCODING_TIMEOUT_SECONDS == expected
