"""WP-06 6.9: constructing the container must not build the Compositor/Renderer.

State-only commands (``job status``, ``job config``, ``init``) build a
:class:`SystemContainer` to reach the orchestrator, but never run the pipeline.
Eagerly wiring ``CompositorContainer``/``RendererContainer`` made every such
invocation load native machinery. These tests pin that the wiring is deferred to
first pipeline use and happens exactly once.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

import modules.system.src.root_system_container as container_module
from modules.shared.src.taxonomy_common_vo import (
    FilePath,
    Uuid,
)
from modules.shared.src.taxonomy_pipeline_state_vo import PipelineProgress
from modules.system.src.contract_system_protocol import (
    ISystemPipelineProtocol,
)
from modules.system.src.taxonomy_system_vo import (
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


class _StubPipeline(ISystemPipelineProtocol):
    """Duck-typed pipeline that records how often it is reached."""

    def __init__(self) -> None:
        self.renders = 0

    @property
    def active(self) -> bool:
        return False

    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        self.renders += 1
        raise NotImplementedError

    def cancel(self) -> ToggleVO:
        return ToggleVO(value=False)


def test_deferred_pipeline_builds_once_and_caches() -> None:
    calls: list[int] = []

    class _StubPipeline(ISystemPipelineProtocol):
        """Duck-typed pipeline that records how often it is reached."""

        def __init__(self) -> None:
            self.renders = 0

        @property
        def active(self) -> bool:
            return False

        def render(
            self,
            run_id: Uuid,
            request: RenderRequestVO,
            progress_callback: Callable[[PipelineProgress], None],
        ) -> SystemPipelineResultVO:
            self.renders += 1
            return SystemPipelineResultVO(
                video_path=FilePath(value="/scratch/out.mp4"),
                scripting_manifest_path=FilePath(value="/scratch/scripting.json"),
                animator_manifest_path=FilePath(value="/scratch/animator.json"),
                total_frames=1,
                frame_rate=30.0,
            )

        def cancel(self) -> ToggleVO:
            return ToggleVO(value=False)

    def _factory(raster_backend: str | None = None) -> _StubPipeline:
        calls.append(1)
        return _StubPipeline()

    deferred = container_module._DeferredPipeline(_factory)
    assert calls == []  # nothing built at construction

    assert deferred.active is False
    assert len(calls) == 0  # active uses cache, does not construct
    deferred.cancel()
    assert deferred.active is False
    assert len(calls) == 0  # cancel uses cache, does not construct

    # The first render on THIS deferred instance triggers construction.
    deferred.render(
        Uuid(),
        RenderRequestVO(input_path=FilePath(value="fixture.psd")),
        lambda _: None,
    )
    assert calls == [1]

    # A subsequent active/cancel call uses the cache.
    assert deferred.active is False
    assert len(calls) == 1


def test_container_construction_never_builds_compositor_or_renderer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _forbidden(*_: object) -> None:
        raise AssertionError("pipeline machinery built during construction")

    monkeypatch.setattr(
        container_module.SystemContainer, "_build_default_pipeline", _forbidden
    )

    container = container_module.SystemContainer()

    assert isinstance(container.pipeline, container_module._DeferredPipeline)
    assert container._compositor_container is None
    assert container._renderer_container is None


def test_explicit_pipeline_bypasses_the_deferral() -> None:
    stub = _StubPipeline()
    container = container_module.SystemContainer(pipeline=stub)
    assert container.pipeline is stub
    assert not isinstance(container.pipeline, container_module._DeferredPipeline)
