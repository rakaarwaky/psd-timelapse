"""Unit tests for DebugAggregateImpl's execute() verb dispatch.

Each test exercises exactly one dispatch arm of ``execute`` with a
mock capability double, verifying operand validation and response shape.
No real rendering, no filesystem I/O beyond ``_debug_dir`` which uses
``XDGPaths.cache_dir()`` — monkeypatched to a tmp directory.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from modules.debug.src.capabilities_debug_composition import DebugAggregateImpl
from modules.debug.src.taxonomy_debug_vo import (
    DebugOperationVO,
    DebugRequestVO,
    DebugSubdirVO,
)
from modules.shared.src.common.taxonomy_common_error import DomainValidationError
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO


def _impl() -> tuple[DebugAggregateImpl, dict[str, MagicMock]]:
    """Build DebugAggregateImpl with every collaborator mocked.

    Returns:
        (impl, mocks) where ``mocks`` is a dict keyed by dependency name.
    """
    mocks: dict[str, MagicMock] = {
        "scripting": MagicMock(spec_set=["orchestrate"]),
        "animator": MagicMock(spec_set=["orchestrate"]),
        "design_mockup": MagicMock(),
        "photoshop_ui": MagicMock(),
        "interaction_ui": MagicMock(),
        "debug_inspection": MagicMock(spec_set=["compose_debug_frame", "compose_cursor_frame"]),
    }
    impl = DebugAggregateImpl(
        scripting=mocks["scripting"],
        animator=mocks["animator"],
        design_mockup=mocks["design_mockup"],
        photoshop_ui=mocks["photoshop_ui"],
        interaction_ui=mocks["interaction_ui"],
        debug_inspection=mocks["debug_inspection"],
    )
    return impl, mocks


@pytest.fixture(autouse=True)
def _patch_xdg_cache_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Redirect ``XDGPaths.cache_dir()`` to a per-test tmp directory.

    This prevents the tests from writing to or sweeping the real user cache.
    """
    from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

    monkeypatch.setattr(
        XDGPaths,
        "cache_dir",
        staticmethod(lambda: tmp_path / "cache"),
    )
    (tmp_path / "cache").mkdir(parents=True, exist_ok=True)


# ── RESOLVE_DEBUG_DIR ────────────────────────────────────────────────────────

def test_resolve_debug_dir_creates_xdg_subdir() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(
        operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
        subdir=DebugSubdirVO(value="ui-test"),
    )
    response = impl.execute(request)
    assert response.operation is DebugOperationVO.RESOLVE_DEBUG_DIR
    assert response.debug_dir is not None
    created = Path(response.debug_dir.value)
    assert created.is_dir(), f"expected {created} to exist"


def test_resolve_debug_dir_honours_explicit_dir(tmp_path: Path) -> None:
    impl, _ = _impl()
    explicit = tmp_path / "my-override-dir"
    request = DebugRequestVO(
        operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
        subdir=DebugSubdirVO(value="irrelevant"),
        explicit_dir=FilePath(value=str(explicit)),
    )
    response = impl.execute(request)
    assert Path(response.debug_dir.value) == explicit


def test_resolve_debug_dir_requires_subdir() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RESOLVE_DEBUG_DIR)
    with pytest.raises(ValueError, match="requires a subdir"):
        impl.execute(request)


# ── RUN_UI ───────────────────────────────────────────────────────────────────

def test_run_ui_requires_file_path() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RUN_UI)
    with pytest.raises(ValueError, match="requires a file_path"):
        impl.execute(request)


def test_run_ui_dispatches_with_frame_index_and_output_path(
    tmp_path: Path,
) -> None:
    impl, mocks = _impl()
    psd = tmp_path / "demo.psd"
    out = tmp_path / "out" / "frame.png"

    # Patch load_psd_root_layers to return empty dict (no real PSD needed)
    from modules.debug.src import capabilities_debug_composition as comp_mod

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(
        comp_mod, "load_psd_root_layers", lambda _p: {}
    )
    # Mock photoshop_ui.generate_photoshop_ui to return a PIL Image
    from PIL import Image

    mocks["photoshop_ui"].generate_photoshop_ui.return_value = Image.new(
        "RGBA", (10, 10)
    )
    # Mock scripting.orchestrate to write a minimal manifest
    import json

    def fake_orchestrate(file_path, **kwargs):
        out_path = Path(kwargs["output_path"].value)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps({"layers": [], "total_frames": 2}), encoding="utf-8"
        )
        from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO

        return ManifestPathVO(value=str(out_path))

    mocks["scripting"].orchestrate = fake_orchestrate

    def fake_animator_orchestrate(*, manifest_path, output_path, psd_path):
        out_path = Path(output_path.value)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps({"layers": {}, "total_frames": 2}), encoding="utf-8"
        )
        return out_path

    mocks["animator"].orchestrate = fake_animator_orchestrate

    request = DebugRequestVO(
        operation=DebugOperationVO.RUN_UI,
        file_path=PsdFilePathVO(value=str(psd)),
        frame_index=1,
        output_path=FilePath(value=str(out)),
    )
    response = impl.execute(request)
    assert response.exit_code == 0
    assert out.exists(), "expected output PNG to be written"
    monkeypatch.undo()


# ── RUN_MOCKUP ───────────────────────────────────────────────────────────────

def test_run_mockup_requires_file_path() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RUN_MOCKUP)
    with pytest.raises(ValueError, match="requires a file_path"):
        impl.execute(request)


def test_run_mockup_dispatch_calls_build_assets_and_render(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Stub the private helpers and verify the dispatch path end-to-end.

    Patch ``_build_assets``, ``_target_frame_indices``, and
    ``_render_mockup_frames`` so we only test the dispatch glue.
    """
    impl, _ = _impl()
    psd = tmp_path / "demo.psd"

    fake_bundle = MagicMock()
    fake_bundle.total_frames = 10
    fake_bundle.psd_path = psd
    monkeypatch.setattr(impl, "_build_assets", lambda *a, **kw: fake_bundle)
    monkeypatch.setattr(
        impl, "_render_mockup_frames", lambda *a, **kw: []
    )

    request = DebugRequestVO(
        operation=DebugOperationVO.RUN_MOCKUP,
        file_path=PsdFilePathVO(value=str(psd)),
        frame_index=3,
        output_dir=FilePath(value=str(tmp_path / "out")),
        contact_sheet=False,
    )
    response = impl.execute(request)
    assert response.operation is DebugOperationVO.RUN_MOCKUP
    assert response.exit_code == 0


# ── RUN_CURSOR ───────────────────────────────────────────────────────────────

def test_run_cursor_requires_file_path() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RUN_CURSOR)
    with pytest.raises(ValueError, match="requires a file_path"):
        impl.execute(request)


def test_run_cursor_dispatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    impl, _ = _impl()
    psd = tmp_path / "demo.psd"

    fake_bundle = MagicMock()
    fake_bundle.total_frames = 5
    fake_bundle.psd_path = psd
    monkeypatch.setattr(impl, "_build_assets", lambda *a, **kw: fake_bundle)
    monkeypatch.setattr(impl, "_build_cursor_assets", lambda *a: fake_bundle)
    monkeypatch.setattr(
        impl, "_render_cursor_frames", lambda *a, **kw: None
    )

    request = DebugRequestVO(
        operation=DebugOperationVO.RUN_CURSOR,
        file_path=PsdFilePathVO(value=str(psd)),
        frame_index=2,
        output_dir=FilePath(value=str(tmp_path / "out")),
    )
    response = impl.execute(request)
    assert response.operation is DebugOperationVO.RUN_CURSOR
    assert response.exit_code == 0


# ── RUN_INSPECT ──────────────────────────────────────────────────────────────

def test_run_inspect_requires_file_path() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RUN_INSPECT)
    with pytest.raises(ValueError, match="requires a file_path"):
        impl.execute(request)


def test_run_inspect_dispatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    impl, _ = _impl()
    psd = tmp_path / "demo.psd"

    # Patch load_psd_root_layers to return an empty mapping
    from modules.debug.src import capabilities_debug_composition as comp_mod

    monkeypatch.setattr(comp_mod, "load_psd_root_layers", lambda _p: {})

    # Patch infer_scene_bounds to return a plausible geometry
    monkeypatch.setattr(
        comp_mod, "infer_scene_bounds", lambda _li: ((100, 200), (0, 0))
    )

    request = DebugRequestVO(
        operation=DebugOperationVO.RUN_INSPECT,
        file_path=PsdFilePathVO(value=str(psd)),
        as_json=False,
    )
    response = impl.execute(request)
    assert response.operation is DebugOperationVO.RUN_INSPECT
    assert response.exit_code == 0


def test_target_frame_indices_rejects_out_of_range_indices() -> None:
    for frame_index in (-1, 5):
        with pytest.raises(DomainValidationError, match="Frame index"):
            DebugAggregateImpl._target_frame_indices(frame_index, total_frames=5)


def test_target_frame_indices_accepts_last_frame() -> None:
    assert DebugAggregateImpl._target_frame_indices(4, total_frames=5) == [4]


# ── RUN_MOCKUP_FROM_SCENE / RUN_CURSOR_FROM_SCENE ────────────────────────────

def test_run_mockup_from_scene_requires_scene() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RUN_MOCKUP_FROM_SCENE)
    with pytest.raises(ValueError, match="requires a scene"):
        impl.execute(request)


def test_run_cursor_from_scene_requires_scene() -> None:
    impl, _ = _impl()
    request = DebugRequestVO(operation=DebugOperationVO.RUN_CURSOR_FROM_SCENE)
    with pytest.raises(ValueError, match="requires a scene"):
        impl.execute(request)


# ── compose_debug_frame / compose_cursor_frame delegation ──────────────────

def test_compose_debug_frame_delegates_to_inspection() -> None:
    impl, mocks = _impl()
    from modules.debug.src.taxonomy_debug_vo import DebugFrameRequestVO

    request = DebugFrameRequestVO(
        camera=MagicMock(),
        output_path=FilePath(value="/tmp/frame.png"),
    )
    expected = FilePath(value="/tmp/frame.png")
    mocks["debug_inspection"].compose_debug_frame.return_value = expected

    result = impl.compose_debug_frame(request)
    assert result is expected
    mocks["debug_inspection"].compose_debug_frame.assert_called_once_with(request)


def test_compose_cursor_frame_delegates_to_inspection() -> None:
    impl, mocks = _impl()
    from modules.debug.src.taxonomy_debug_vo import DebugCursorFrameRequestVO

    request = DebugCursorFrameRequestVO(
        output_path=FilePath(value="/tmp/cursor.png"),
    )
    expected = FilePath(value="/tmp/cursor.png")
    mocks["debug_inspection"].compose_cursor_frame.return_value = expected

    result = impl.compose_cursor_frame(request)
    assert result is expected
    mocks["debug_inspection"].compose_cursor_frame.assert_called_once_with(request)
