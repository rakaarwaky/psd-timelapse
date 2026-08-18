from __future__ import annotations

from pathlib import Path
from threading import Event, Thread

import pytest

from modules.compositor.src.agent_compositor_orchestrator import (
    CompositorOrchestrator,
    VideoRunRequest,
)


def _callbacks(events: list[str]) -> dict[str, object]:
    def extract_layers(_psd_path: Path) -> object:
        events.append("extract")
        return {"layers": True}

    def build_canvas(_extracted: object, _output_size: tuple[int, int]) -> object:
        events.append("canvas")
        return {"mapping": True}

    def interaction(_extracted: object, _canvas: object, frame_index: int) -> object:
        events.append(f"interaction:{frame_index}")
        return ("interaction", frame_index)

    def photoshop(_extracted: object, _canvas: object, frame_index: int) -> object:
        events.append(f"photoshop:{frame_index}")
        return ("photoshop", frame_index)

    def design_mockup(
        _extracted: object,
        _canvas: object,
        _capabilities: object,
        frame_index: int,
    ) -> tuple[object, ...]:
        events.append(f"design_mockup:{frame_index}")
        return (("design_mockup", frame_index),)

    def project(
        _canvas: object,
        interaction_result: object,
        photoshop_result: object,
        design_mockup_result: tuple[object, ...],
        frame_index: int,
    ) -> object:
        events.append(f"project:{frame_index}")
        assert interaction_result[1] == frame_index
        assert photoshop_result[1] == frame_index
        assert design_mockup_result[0][1] == frame_index
        return ("projected", frame_index)

    def render(scene_frame: object) -> object:
        events.append(f"render:{scene_frame[1]}")
        return scene_frame

    def encode(frame: object) -> None:
        events.append(f"encode:{frame[1]}")

    def finalize() -> None:
        events.append("finalize")

    return {
        "extract_layers": extract_layers,
        "build_canvas": build_canvas,
        "prepare_interaction_ui": interaction,
        "prepare_photoshop_ui": photoshop,
        "prepare_design_mockup": design_mockup,
        "project_frame": project,
        "render_frame": render,
        "encode_frame": encode,
        "finalize_encoding": finalize,
    }


def test_orchestrator_enforces_barriers_and_sequential_encoding(tmp_path: Path) -> None:
    events: list[str] = []
    callbacks = _callbacks(events)
    orchestrator = CompositorOrchestrator()

    orchestrator.execute_one_video(
        VideoRunRequest(
            psd_path=tmp_path / "input.psd",
            output_path=tmp_path / "output.mp4",
            total_frames=2,
            work_dir=tmp_path / "work",
        ),
        **callbacks,
    )

    assert events[:2] == ["extract", "canvas"]
    assert events.index("project:0") > max(
        events.index("interaction:0"),
        events.index("photoshop:0"),
        events.index("design_mockup:0"),
    )
    assert events.index("project:1") > events.index("encode:0")
    assert events[-1] == "finalize"
    assert orchestrator.active is False


def test_orchestrator_rejects_second_video_while_first_is_active(tmp_path: Path) -> None:
    started = Event()
    release = Event()
    worker_error: list[BaseException] = []
    orchestrator = CompositorOrchestrator()
    callbacks = _callbacks([])

    def blocking_extract(_psd_path: Path) -> object:
        started.set()
        release.wait(timeout=5.0)
        return {"layers": True}

    callbacks["extract_layers"] = blocking_extract

    def run_first() -> None:
        try:
            orchestrator.execute_one_video(
                VideoRunRequest(
                    psd_path=tmp_path / "first.psd",
                    output_path=tmp_path / "first.mp4",
                    total_frames=0,
                    work_dir=tmp_path / "first-work",
                ),
                **callbacks,
            )
        except BaseException as error:
            worker_error.append(error)

    thread = Thread(target=run_first)
    thread.start()
    assert started.wait(timeout=5.0)
    with pytest.raises(RuntimeError, match="already processes one video"):
        orchestrator.execute_one_video(
            VideoRunRequest(
                psd_path=tmp_path / "second.psd",
                output_path=tmp_path / "second.mp4",
                total_frames=0,
                work_dir=tmp_path / "second-work",
            ),
            **_callbacks([]),
        )
    release.set()
    thread.join(timeout=5.0)
    assert not worker_error
