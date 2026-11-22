"""Unit and contract coverage for the thin CLI surfaces."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorOperationVO,
    AnimatorResponseVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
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
    ScriptingOperationVO,
    ScriptingResponseVO,
)
from modules.shared.src.system.taxonomy_system_vo import (
    ProgressSnapshotVO,
    SystemConfigVO,
    SystemOperationVO,
    SystemResponseVO,
)


def _parse_response(layers: list) -> ScriptingResponseVO:
    return ScriptingResponseVO(operation=ScriptingOperationVO.PARSE_PSD, layers=layers)


def _classify_response(classifications: list) -> ScriptingResponseVO:
    return ScriptingResponseVO(
        operation=ScriptingOperationVO.CLASSIFY_LAYERS,
        classifications=classifications,
    )


def test_scripting_surface_delegates_typed_operations(capsys) -> None:
    parse_response = _parse_response(
        [
            SimpleNamespace(display_name="Background"),
            SimpleNamespace(display_name="Artwork"),
        ]
    )
    classify_response = _classify_response(
        [LayerClassificationVO(category="design", reason="fixture")]
    )
    validate_response = ScriptingResponseVO(
        operation=ScriptingOperationVO.VALIDATE_PSD,
        psd_info=SimpleNamespace(
            width=1080, height=1920, layer_count=2, top_level_count=2
        ),
    )
    orchestrate_response = ScriptingResponseVO(
        operation=ScriptingOperationVO.ORCHESTRATE,
        manifest_path=ManifestPathVO(value="manifest.json"),
    )

    def _execute(request):
        op = request.operation
        if op is ScriptingOperationVO.PARSE_PSD:
            return parse_response
        if op is ScriptingOperationVO.CLASSIFY_LAYERS:
            return classify_response
        if op is ScriptingOperationVO.VALIDATE_PSD:
            return validate_response
        if op is ScriptingOperationVO.ORCHESTRATE:
            return orchestrate_response
        raise AssertionError(f"unexpected operation: {op}")

    aggregate = Mock()
    aggregate.execute.side_effect = _execute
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


def test_animator_surface_uses_current_manifest_contract(capsys) -> None:
    response = AnimatorResponseVO(
        operation=AnimatorOperationVO.ORCHESTRATE,
        manifest_path=FilePath(value="animator.json"),
    )
    aggregate = Mock()
    aggregate.execute.return_value = response
    command = AnimatorCommand(aggregate)
    manifest_path = FilePath(value="scripting.json")

    assert command.run_pipeline(manifest_path) == 0
    output = capsys.readouterr().out
    assert "animator.json" in output


def test_system_surface_serializes_typed_controller_results(capsys) -> None:
    aggregate = Mock()

    def _execute(request):
        if request.operation == SystemOperationVO.LOAD_CONFIG:
            return SystemResponseVO(
                operation=request.operation, config=SystemConfigVO()
            )
        if request.operation == SystemOperationVO.GET_STATE:
            return SystemResponseVO(
                operation=request.operation, state=PipelineStage.IDLE
            )
        if request.operation == SystemOperationVO.GET_PROGRESS:
            return SystemResponseVO(
                operation=request.operation,
                progress=ProgressSnapshotVO(
                    run_id=Uuid(),
                    progress=PipelineProgress(
                        stage=PipelineStage.IDLE, current=0, total=0
                    ),
                ),
            )
        raise AssertionError(f"unexpected operation: {request.operation}")

    aggregate.execute.side_effect = _execute
    command = SystemCommand(aggregate)

    assert command.run_config() == 0
    assert command.run_status() == 0
    output = capsys.readouterr().out
    assert '"width": 1080' in output
    assert '"state": "idle"' in output


def test_cli_package_excludes_removed_compositor_surface() -> None:
    import modules.cli.src as cli_package

    assert not hasattr(cli_package, "CompositorCommand")
