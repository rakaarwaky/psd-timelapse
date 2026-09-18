"""Unit and acceptance tests for CLI debug and inspection surfaces."""

from __future__ import annotations

from pathlib import Path

import modules.root_cli_main_entry as entrypoint
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

FIXTURE_PSD = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


def test_debug_command_ui_render(tmp_path: Path) -> None:
    """Render one transparent Photoshop UI shell frame to disk."""
    cmd = entrypoint.build_debug_command()
    out_path = tmp_path / "ui-test.png"
    ret = cmd.run_ui(
        PsdFilePathVO(value=str(FIXTURE_PSD)), frame_index=10, output_path=out_path
    )
    assert ret == 0
    assert out_path.exists()
    assert out_path.stat().st_size > 0


def test_debug_command_mockup_render(tmp_path: Path) -> None:
    """Render a mockup debug frame plus contact sheet into tmp output."""
    cmd = entrypoint.build_debug_command()
    ret = cmd.run_mockup(
        PsdFilePathVO(value=str(FIXTURE_PSD)),
        frame_index=10,
        output_dir=tmp_path,
        contact_sheet=True,
    )
    assert ret == 0
    assert (tmp_path / "frame-0010.png").exists()
    assert (tmp_path / "contact-sheet.png").exists()


def test_debug_command_cursor_render(tmp_path: Path) -> None:
    """Render an isolated cursor overlay frame into tmp output."""
    cmd = entrypoint.build_debug_command()
    ret = cmd.run_cursor(
        PsdFilePathVO(value=str(FIXTURE_PSD)),
        frame_index=10,
        output_dir=tmp_path,
    )
    assert ret == 0
    assert (tmp_path / "cursor-frame-0010.png").exists()


def test_cli_dispatch_debug_ui(tmp_path: Path) -> None:
    """Dispatch debug ui with frame and output options through the CLI."""
    target = tmp_path / "cli-ui.png"
    ret = entrypoint.main(
        ["debug", "ui", str(FIXTURE_PSD), "--frame", "5", "--output", str(target)]
    )
    assert ret == 0
    assert target.exists()


def test_cli_dispatch_debug_mockup(tmp_path: Path) -> None:
    """Dispatch debug mockup with contact sheet option through the CLI."""
    ret = entrypoint.main(
        [
            "debug",
            "mockup",
            str(FIXTURE_PSD),
            "--frame",
            "5",
            "--output-dir",
            str(tmp_path),
            "--contact-sheet",
        ]
    )
    assert ret == 0
    assert (tmp_path / "frame-0005.png").exists()
    assert (tmp_path / "contact-sheet.png").exists()


def test_cli_dispatch_debug_cursor(tmp_path: Path) -> None:
    """Dispatch debug cursor with output-dir option through the CLI."""
    ret = entrypoint.main(
        [
            "debug",
            "cursor",
            str(FIXTURE_PSD),
            "--frame",
            "5",
            "--output-dir",
            str(tmp_path),
        ]
    )
    assert ret == 0
    assert (tmp_path / "cursor-frame-0005.png").exists()


def test_debug_default_dir_lives_under_xdg_cache_and_is_swept(
    monkeypatch, tmp_path: Path
) -> None:
    """WP-06 6.12: default debug output goes to the cache dir and never accumulates.

    A prior run's frames are removed before the next writes; an explicit dir is
    used untouched so a caller never loses content it asked to keep.
    """
    from modules.compositor.src.contract_compositor_debug_aggregate import (
        CompositorDebugAggregate,
    )

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))

    first = CompositorDebugAggregate.debug_dir("mockup-foo", None)
    assert str(tmp_path) in str(first)
    (first / "stale.png").write_bytes(b"x")
    second = CompositorDebugAggregate.debug_dir("mockup-foo", None)
    assert second == first
    assert not (second / "stale.png").exists()

    explicit = tmp_path / "keep-me"
    explicit.mkdir()
    (explicit / "precious.txt").write_bytes(b"x")
    resolved = CompositorDebugAggregate.debug_dir("mockup-foo", explicit)
    assert resolved == explicit
    assert (explicit / "precious.txt").exists()
