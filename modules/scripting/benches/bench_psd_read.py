"""Benchmarks for the PSD read/parse path (dominant scripting cost)."""

from pathlib import Path

import pytest

from modules.scripting.src.capabilities_psdtools_adapter import (
    CapabilitiesPsdToolsAdapter,
)

# Register the shared scripting bench fixtures (conftest.py is not a legal
# benches/ filename under AES103, so pytest_plugins carries them instead).
pytest_plugins = ["bench_scripting_fixtures"]

# Worktree root holds fixtures/ alongside modules/.
_FIXTURE_DIR = Path(__file__).resolve().parents[3] / "fixtures"

# fixtures/corrupt.psd and fixtures/empty.psd are unreadable or zero-layer on
# purpose for the scripting negative paths (root SCRIPT-01). A benchmark times
# the readable path, so they stay out of the timing set.
_NEGATIVE_FIXTURES = frozenset({"corrupt.psd", "empty.psd"})
PSD_FILES = sorted(
    path for path in _FIXTURE_DIR.glob("*.psd") if path.name not in _NEGATIVE_FIXTURES
)


def _open(path: str):
    """Open a PSD for metadata only — no layer rendering."""
    from psd_tools import PSDImage

    return PSDImage.open(path)


@pytest.fixture(params=PSD_FILES, ids=lambda p: p.name)
def psd_path(request) -> str:
    """Resolve one real PSD fixture from the worktree."""
    return str(request.param)


def test_bench_psd_open(benchmark, psd_path):
    """Read PSD metadata only (no composite/render)."""
    benchmark(_open, psd_path)


def test_bench_get_psd_info(benchmark, psd_path):
    """Return canvas + layer-count metadata (no pixel rendering)."""
    adapter = CapabilitiesPsdToolsAdapter()
    benchmark(adapter.get_psd_info, psd_path)


def test_bench_load_psd_for_input(benchmark, psd_path):
    """Full read path: parse, derive tight bbox + oriented extent per layer.

    This is where psd-tools composite() pixel rendering dominates.
    """
    adapter = CapabilitiesPsdToolsAdapter()
    benchmark(adapter.load_psd_for_input, psd_path)
