"""End-to-end debug aggregate rendering through the public CLI against a fixture."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from modules.root_cli_main_entry import main
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

_FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


def test_debug_cursor_cli_renders_frame_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run the cursor flow through CLI, aggregate, and rasterizer in one path."""
    cache = tmp_path / "cache"
    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: cache))
    output_dir = tmp_path / "cursor-e2e"

    code = main(["debug", "cursor", str(_FIXTURE), "-f", "0", "-o", str(output_dir)])

    frame = output_dir / "cursor-frame-0000.png"
    assert code == 0
    assert frame.is_file()
    with Image.open(frame) as image:
        assert image.size == (1080, 1920)
    assert (output_dir / "scripting.json").is_file()
    assert (output_dir / "animator.json").is_file()
    assert not cache.exists()


def test_debug_mockup_cli_renders_contact_sheet_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / "cache"
    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: cache))
    output_dir = tmp_path / "mockup-e2e"

    code = main(
        [
            "debug",
            "mockup",
            str(_FIXTURE),
            "-f",
            "0",
            "-o",
            str(output_dir),
            "--contact-sheet",
        ]
    )

    frame = output_dir / "frame-0000.png"
    sheet = output_dir / "contact-sheet.png"
    assert code == 0
    assert frame.is_file()
    assert sheet.is_file()
    with Image.open(sheet) as image:
        assert image.size[0] > 0 and image.size[1] > 0
