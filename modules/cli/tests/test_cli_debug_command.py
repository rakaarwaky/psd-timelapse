"""Unit and acceptance tests for CLI debug and inspection surfaces."""

from __future__ import annotations

from pathlib import Path

import modules.root_cli_main_entry as entrypoint
from modules.cli.src.surface_cli_debug_command import DebugCommand
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

FIXTURE_PSD = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


def test_debug_command_inspect_text(capsys) -> None:
    """Print human-readable scene diagnostics for a fixture PSD."""
    cmd = DebugCommand()
    ret = cmd.run_inspect(PsdFilePathVO(value=str(FIXTURE_PSD)), json_output=False)
    assert ret == 0
    out = capsys.readouterr().out
    assert "PSD Scene Geometry Diagnostics" in out
    assert "Scene Size" in out
    assert "Document Viewport" in out


def test_debug_command_inspect_json(capsys) -> None:
    """Emit machine-readable scene diagnostics as JSON."""
    cmd = DebugCommand()
    ret = cmd.run_inspect(PsdFilePathVO(value=str(FIXTURE_PSD)), json_output=True)
    assert ret == 0
    out = capsys.readouterr().out
    assert '"scene_size"' in out
    assert '"document_rect"' in out


def test_debug_command_ui_render(tmp_path: Path) -> None:
    """Render one transparent Photoshop UI shell frame to disk."""
    cmd = DebugCommand()
    out_path = tmp_path / "ui-test.png"
    ret = cmd.run_ui(PsdFilePathVO(value=str(FIXTURE_PSD)), frame_index=10, output_path=out_path)
    assert ret == 0
    assert out_path.exists()
    assert out_path.stat().st_size > 0


def test_debug_command_mockup_render(tmp_path: Path) -> None:
    """Render a mockup debug frame plus contact sheet into tmp output."""
    cmd = DebugCommand()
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
    cmd = DebugCommand()
    ret = cmd.run_cursor(
        PsdFilePathVO(value=str(FIXTURE_PSD)),
        frame_index=10,
        output_dir=tmp_path,
    )
    assert ret == 0
    assert (tmp_path / "cursor-frame-0010.png").exists()


def test_cli_dispatch_compositor_inspect(capsys) -> None:
    """Route the compositor inspect subcommand through the CLI entry."""
    ret = entrypoint.main(["compositor", "inspect", str(FIXTURE_PSD)])
    assert ret == 0
    out = capsys.readouterr().out
    assert "PSD Scene Geometry Diagnostics" in out


def test_cli_dispatch_debug_inspect_json(capsys) -> None:
    """Dispatch debug inspect with --json through the CLI entry."""
    ret = entrypoint.main(["debug", "inspect", str(FIXTURE_PSD), "--json"])
    assert ret == 0
    out = capsys.readouterr().out
    assert '"scene_size"' in out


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
    ret = entrypoint.main([
        "debug",
        "mockup",
        str(FIXTURE_PSD),
        "--frame",
        "5",
        "--output-dir",
        str(tmp_path),
        "--contact-sheet",
    ])
    assert ret == 0
    assert (tmp_path / "frame-0005.png").exists()
    assert (tmp_path / "contact-sheet.png").exists()


def test_cli_dispatch_debug_cursor(tmp_path: Path) -> None:
    """Dispatch debug cursor with output-dir option through the CLI."""
    ret = entrypoint.main([
        "debug",
        "cursor",
        str(FIXTURE_PSD),
        "--frame",
        "5",
        "--output-dir",
        str(tmp_path),
    ])
    assert ret == 0
    assert (tmp_path / "cursor-frame-0005.png").exists()
