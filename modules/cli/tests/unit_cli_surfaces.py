"""Unit and contract coverage for the thin CLI surfaces."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
)
from modules.shared.src.system.taxonomy_system_vo import (
    ProgressSnapshotVO,
    SystemConfigVO,
)


def test_scripting_surface_delegates_typed_operations(capsys) -> None:
    aggregate = Mock()
    aggregate.parse_psd.return_value = [
        SimpleNamespace(display_name="Background"),
        SimpleNamespace(display_name="Artwork"),
    ]
    aggregate.classify_layers.return_value = [
        LayerClassificationVO(category="design", reason="fixture")
    ]
    aggregate.validate_psd.return_value = SimpleNamespace(
        width=1080, height=1920, layer_count=2, top_level_count=2
    )
    aggregate.orchestrate.return_value = ManifestPathVO(value="manifest.json")
    command = ScriptingCommand(aggregate)
    psd_path = PsdFilePathVO(value="fixture.psd")

    assert command.run_parse(psd_path) == 0
    assert command.run_classify(psd_path) == 0
    assert command.run_validate(psd_path) == 0
    assert command.run_pipeline(psd_path) == 0
    output = capsys.readouterr().out
    assert "Background" in output
    assert "design" in output
    assert "1080 x 1920 px" in output
    assert "manifest.json" in output
    aggregate.orchestrate.assert_called_once_with(
        psd_path,
        options=None,
        output_path=None,
    )


def test_animator_surface_uses_current_manifest_contract(capsys) -> None:
    aggregate = Mock()
    manifest = ScriptingManifest(
        psd_path="fixture.psd",
        total_frames=30,
        fps=30.0,
        duration_seconds=1.0,
        layers=[],
    )
    aggregate.read_manifest.return_value = manifest
    aggregate.calculate_timeline.return_value = SimpleNamespace(
        layers={}, duration_seconds=1.0, fps=30.0
    )
    aggregate.write_manifest.return_value = FilePath(value="animator.json")
    aggregate.orchestrate.return_value = FilePath(value="animator.json")
    command = AnimatorCommand(aggregate)
    manifest_path = FilePath(value="scripting.json")

    assert command.run_read_manifest(manifest_path) == 0
    assert command.run_calculate_timeline(manifest_path) == 0
    assert command.run_write_manifest(manifest_path) == 0
    assert command.run_pipeline(manifest_path) == 0
    output = capsys.readouterr().out
    assert "30 frames" in output
    assert "Timeline" in output
    assert "animator.json" in output
    aggregate.write_manifest.assert_called_once()
    aggregate.orchestrate.assert_called_once_with(
        manifest_path,
        output_path=None,
        psd_path=None,
    )


def test_system_surface_serializes_typed_controller_results(capsys) -> None:
    aggregate = Mock()
    aggregate.load_config.return_value = SystemConfigVO()
    aggregate.get_state.return_value = PipelineStage.IDLE
    aggregate.get_progress.return_value = ProgressSnapshotVO(
        run_id=Uuid(),
        progress=PipelineProgress(stage=PipelineStage.IDLE, current=0, total=0),
    )
    command = SystemCommand(aggregate)

    assert command.run_config() == 0
    assert command.run_status() == 0
    output = capsys.readouterr().out
    assert '"width": 1080' in output
    assert '"state": "idle"' in output


def test_cli_package_excludes_removed_compositor_surface() -> None:
    import modules.cli.src as cli_package

    assert not hasattr(cli_package, "CompositorCommand")
