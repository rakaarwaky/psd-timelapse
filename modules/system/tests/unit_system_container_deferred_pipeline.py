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
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineProgress
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


class _StubPipeline(SystemPipelineProtocol):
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

    def _factory() -> _StubPipeline:
        calls.append(1)
        return _StubPipeline()

    deferred = container_module._DeferredPipeline(_factory)
    assert calls == []  # nothing built at construction

    assert deferred.active is False
    assert len(calls) == 1  # first touch resolves
    deferred.cancel()
    assert deferred.active is False
    assert len(calls) == 1  # cached, never rebuilt


def test_container_construction_never_builds_compositor_or_renderer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("pipeline machinery built during construction")

    monkeypatch.setattr(container_module, "CompositorContainer", _forbidden)
    monkeypatch.setattr(container_module, "RendererContainer", _forbidden)

    container = container_module.SystemContainer()

    assert isinstance(container.pipeline, container_module._DeferredPipeline)


def test_explicit_pipeline_bypasses_the_deferral() -> None:
    stub = _StubPipeline()
    container = container_module.SystemContainer(pipeline=stub)
    assert container.pipeline is stub
    assert not isinstance(container.pipeline, container_module._DeferredPipeline)
