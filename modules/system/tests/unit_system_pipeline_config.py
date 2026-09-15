"""F-1: the loaded System config must reach the encoder, not be rebuilt per run.

``CapabilitiesSystemPipeline.render`` used to call
``PsdToMp4Config(width=..., height=...)``, discarding the config the container
loaded. Every field fell back to the dataclass default, so a user-set ``preset``
silently no-opped on encoding. These tests pin the carried value and pin the
claim that made dropping ``crf=``/``codec=`` from the container behaviour-neutral.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.renderer.taxonomy_renderer_vo import RenderResultVO
from modules.shared.src.system.taxonomy_system_constant import (
    DEFAULT_CODEC,
    DEFAULT_CRF,
)
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO
from modules.system.src.capabilities_system_configuration import (
    CapabilitiesSystemConfiguration,
)
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline


class _FakeCompositor:
    """Stand-in compositor aggregate returning one fixed scene."""

    def __init__(self, scene: SimpleNamespace) -> None:
        self._scene = scene
        self.active = False

    def set_progress_callback(self, callback: object) -> None:
        return None

    def prepare_scene(self, psd_path: Path, work_dir: Path) -> SimpleNamespace:
        return self._scene

    def iter_frames(self, scene: SimpleNamespace) -> iter:
        return iter(())

    def cancel(self) -> None:
        return None


class _FakeRenderer:
    """Records the config the pipeline handed to ``render_video``."""

    def __init__(self) -> None:
        self.active = False
        self.captured: PsdToMp4Config | None = None

    def set_progress_callback(self, callback: object) -> None:
        return None

    def cancel(self) -> None:
        return None

    def render_video(
        self,
        frames: object,
        total_frames: int,
        fps: float,
        output_path: Path,
        config: PsdToMp4Config | None = None,
        progress_callback: object = None,
    ) -> RenderResultVO:
        self.captured = config
        return RenderResultVO(video_path=output_path, total_frames=1, fps=fps)


def _scene(width: int = 1080, height: int = 1920) -> SimpleNamespace:
    return SimpleNamespace(
        output_size=(width, height),
        total_frames=1,
        fps=30.0,
        scripting_manifest_path=Path("/nonexistent/scripting.json"),
        animator_manifest_path=Path("/nonexistent/animator.json"),
    )


def _request() -> RenderRequestVO:
    return RenderRequestVO(
        input_path=PsdFilePathVO(value="/nonexistent/doc.psd"),
        output_path=FilePath(value="/nonexistent/out.mp4"),
        workspace_path=FilePath(value="/nonexistent/work"),
    )


def _run(pipeline: CapabilitiesSystemPipeline) -> None:
    pipeline.render(
        SimpleNamespace(value="run-1"), _request(), lambda progress: None
    )


def test_injected_preset_reaches_the_renderer() -> None:
    """A configured preset survives the System -> Renderer boundary."""
    renderer = _FakeRenderer()
    pipeline = CapabilitiesSystemPipeline(
        _FakeCompositor(_scene()),
        renderer,
        render_config=PsdToMp4Config(preset="veryslow"),
    )

    _run(pipeline)

    assert renderer.captured is not None
    assert renderer.captured.preset == "veryslow"


def test_frame_size_is_still_overlaid_from_the_scene() -> None:
    """Carrying the config must not stop the scene's size winning for the run."""
    renderer = _FakeRenderer()
    pipeline = CapabilitiesSystemPipeline(
        _FakeCompositor(_scene(width=720, height=1280)),
        renderer,
        render_config=PsdToMp4Config(preset="slow"),
    )

    _run(pipeline)

    assert renderer.captured is not None
    assert (renderer.captured.width, renderer.captured.height) == (720, 1280)
    assert renderer.captured.preset == "slow"


def test_absent_config_falls_back_to_certified_defaults() -> None:
    """The no-argument constructor keeps the pre-F-1 output for locked fields."""
    renderer = _FakeRenderer()
    pipeline = CapabilitiesSystemPipeline(_FakeCompositor(_scene()), renderer)

    _run(pipeline)

    assert renderer.captured == PsdToMp4Config()


def test_dropping_crf_and_codec_from_the_container_changes_nothing() -> None:
    """Why ``root_system_container`` no longer passes ``crf=``/``codec=``.

    ``CapabilitiesSystemConfiguration._build_config`` sources both fields from
    the module constants, never from the parsed override values, and locked keys
    are rejected before that. So the two arguments could only ever restate the
    ``PsdToMp4Config`` dataclass defaults.
    """
    assert PsdToMp4Config().crf == DEFAULT_CRF
    assert PsdToMp4Config().codec == DEFAULT_CODEC

    defaults = CapabilitiesSystemConfiguration().load()
    assert PsdToMp4Config(preset=defaults.preset.value).crf == defaults.crf.value
    assert PsdToMp4Config(preset=defaults.preset.value).codec == defaults.codec.value


@pytest.mark.parametrize("locked", ["crf", "codec", "width", "height", "fps"])
def test_locked_fields_cannot_be_reached_from_a_config_file(
    tmp_path: Path, locked: str
) -> None:
    """No override channel exists for a locked field, so F-1 cannot leak one."""
    config_file = tmp_path / "config.json"
    config_file.write_text(f'{{"{locked}": 1}}', encoding="utf-8")

    with pytest.raises(ConfigurationError):
        CapabilitiesSystemConfiguration(
            config_path=FilePath(value=str(config_file))
        ).load()
