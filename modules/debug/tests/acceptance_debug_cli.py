"""Acceptance test: CLI debug subcommands exit 0 against the fixture PSD.

DRives ``root_cli_main_entry.main`` in-process with the fixture PSD, asserting
every debug verb returns exit code 0 and writes its artefact into a tmp output
directory (never the real XDG cache).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from modules.root_cli_main_entry import main

_FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


def _output_root(tmp_path: Path) -> Path:
    out = tmp_path / "debug-acceptance"
    out.mkdir()
    return out


def test_debug_ui_acceptance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: tmp_path / "cache"))
    out = _output_root(tmp_path) / "ui.png"
    code = main(["debug", "ui", str(_FIXTURE), "-f", "0", "-o", str(out)])
    assert code == 0
    assert out.exists()


def test_debug_mockup_acceptance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: tmp_path / "cache"))
    out_dir = _output_root(tmp_path) / "mockup"
    code = main(
        [
            "debug",
            "mockup",
            str(_FIXTURE),
            "-f",
            "0",
            "-o",
            str(out_dir),
            "--contact-sheet",
        ]
    )
    assert code == 0
    assert (out_dir / "frame-0000.png").exists()
    assert (out_dir / "contact-sheet.png").exists()


def test_debug_cursor_acceptance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: tmp_path / "cache"))
    out_dir = _output_root(tmp_path) / "cursor"
    code = main(["debug", "cursor", str(_FIXTURE), "-f", "0", "-o", str(out_dir)])
    assert code == 0
    assert (out_dir / "cursor-frame-0000.png").exists()


def test_debug_inspect_acceptance(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["debug", "inspect", str(_FIXTURE), "-j"])
    assert code == 0
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["file"] == str(_FIXTURE)
    assert envelope["scene_size"]["width"] > 0


def test_debug_out_of_range_frame_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: tmp_path / "cache"))
    out_dir = _output_root(tmp_path) / "cursor-bad"
    code = main(["debug", "cursor", str(_FIXTURE), "-f", "99999", "-o", str(out_dir)])
    assert code == 1
    captured = capsys.readouterr()
    assert "out of range" in captured.out + captured.err
    assert not list(out_dir.glob("cursor-frame-*.png"))
