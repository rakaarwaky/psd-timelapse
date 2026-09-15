"""Unit tests for configured run directories (WP-03 item 3.4, finding M4).

``PsdToMp4Config.output_dir``/``workspace_dir`` are overridable settings, so
``prepare()`` must place the run under them instead of ignoring them.
"""

import re
from pathlib import Path

import pytest

from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    SystemConfigVO,
)
from modules.system.src.capabilities_system_workspace import (
    CapabilitiesSystemWorkspace,
)

_RUN_DIR_RE = re.compile(r"sycan-pants-\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s")


def _request(output_path: Path | None = None) -> RenderRequestVO:
    return RenderRequestVO(
        input_path=PsdFilePathVO(value="art/sycan-pants.psd"),
        output_path=FilePath(value=str(output_path)) if output_path else None,
    )


def test_prepare_honours_configured_output_and_workspace_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A configured pair of directories replaces the XDG default, per setting."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))
    config = SystemConfigVO(
        output_dir=FilePath(value=str(tmp_path / "out")),
        workspace_dir=FilePath(value=str(tmp_path / "ws")),
    )

    paths = CapabilitiesSystemWorkspace().prepare(Uuid(), _request(), config)

    output_path = Path(paths.output_path.value)
    workspace_path = Path(paths.workspace_path.value)
    run_name = output_path.parent.name
    assert _RUN_DIR_RE.fullmatch(run_name)
    assert output_path == (tmp_path / "out" / run_name / "sycan-pants.mp4").resolve()
    assert workspace_path == (tmp_path / "ws" / run_name / "manifest").resolve()
    assert workspace_path.is_dir()
    assert Path(paths.log_path.value).parent == output_path.parent / "log"


def test_prepare_defaults_to_the_xdg_data_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With both settings at their default the per-PSD XDG layout is unchanged."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))
    data_dir = tmp_path / "xdg-data" / "psd-timelapse"

    paths = CapabilitiesSystemWorkspace().prepare(Uuid(), _request(), SystemConfigVO())

    output_path = Path(paths.output_path.value)
    assert output_path.parent.parent == data_dir.resolve()
    assert Path(paths.workspace_path.value) == output_path.parent / "manifest"


def test_explicit_request_output_path_still_wins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An operator-supplied output file overrides the configured directory."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))
    chosen = tmp_path / "operator" / "cut.mp4"
    config = SystemConfigVO(
        output_dir=FilePath(value=str(tmp_path / "out")),
        workspace_dir=FilePath(value=str(tmp_path / "ws")),
    )

    paths = CapabilitiesSystemWorkspace().prepare(
        Uuid(), _request(output_path=chosen), config
    )

    assert Path(paths.output_path.value) == chosen.resolve()


def test_missing_input_is_rejected_before_any_run_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FR-002 scenario: a missing PSD path raises and creates no run folder."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))
    workspace = CapabilitiesSystemWorkspace()

    with pytest.raises(FileNotFoundError, match="PSD input not found"):
        workspace.validate_input(
            RenderRequestVO(
                input_path=PsdFilePathVO(value=str(tmp_path / "absent.psd"))
            )
        )
    assert not (tmp_path / "xdg-data" / "psd-timelapse").exists()


def test_unsupported_input_extension_is_rejected(tmp_path: Path) -> None:
    """FR-002 scenario: a non-.psd input is refused before any workspace work.

    ``RenderRequestVO`` is the gate that fires — its check runs at request
    construction, ahead of ``validate_input``'s own extension branch.
    """
    not_a_psd = tmp_path / "artwork.psb"
    not_a_psd.write_bytes(b"8BPS")

    with pytest.raises(ValueError, match="accepts only .psd"):
        RenderRequestVO(input_path=PsdFilePathVO(value=str(not_a_psd)))
