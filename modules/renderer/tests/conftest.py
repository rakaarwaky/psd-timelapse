"""Pytest plugin for the golden-frame visual-regression gate.

Registers ``--baseline-recapture`` so the golden-frame pixel-diff test can
rewrite ``.github/benchmarks/golden_frames.npz`` and
``.github/benchmarks/golden-frame-tolerance.json`` from a fresh CPU render.
"""

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--baseline-recapture",
        action="store_true",
        default=False,
        help="Recapture the golden-frame baseline from a fresh CPU render "
        "(rewrites .github/benchmarks/golden_frames.npz and the tolerance JSON).",
    )


__all__ = ["pytest_addoption"]
