"""Regression lock: the Taxonomy layer carries vocabulary, not behaviour (X-A1).

Scope, stated honestly because a lock that skips everything is no lock:

- Every ``taxonomy_*_constant.py`` under ``modules/shared/src`` must hold
  declarations only — no module-level ``def``, no class.
- Every ``taxonomy_logging_*.py`` must hold no ``def`` and no class at all. That
  is the path merged-plan X-A1 cleaned: the rotating-file behaviour that used to
  sit in ``taxonomy_logging_vo.py`` now lives in
  ``modules/system/src/capabilities_system_logging.py``, so it must not creep
  back. The two statements that quarantine ``psd_timelapse`` from the root logger
  are the accepted remainder and are expression/attribute assignments, not
  definitions, so this file pins them as legal.
- The other ``taxonomy_*_vo.py`` files still hold the shared pure helpers
  ARCHITECTURE.md § 12 documents — camera and raster math for the Renderer, the
  LRU cache primitives for the Compositor, XDG path resolution, hosted-profile
  reads. Those names are recorded below as known debt: the lock refuses a new
  module-level ``def`` anywhere in Taxonomy, and it refuses a stale entry here,
  so paying a debt down (the Renderer and Compositor X-A1 items are still open)
  means editing this list rather than leaving the check blind.
"""

import ast
from pathlib import Path

import pytest

SHARED_SRC = Path(__file__).resolve().parents[1] / "src"

#: Module-level functions Taxonomy still owns, per ARCHITECTURE.md § 12.
KNOWN_TAXONOMY_HELPER_DEBT: dict[str, frozenset[str]] = {
    "common/taxonomy_xdg_paths_vo.py": frozenset(
        {"_get_xdg_dir", "_get_xdg_dirs"}
    ),
    "compositor/taxonomy_compositor_vo.py": frozenset(
        {
            "validate_positive_size",
            "as_float",
            "clean_layer_name",
            "animation_type_of",
            "select_keyframe_at_frame",
            "validate_visible_range",
            "is_layer_active_at_frame",
            "lru_lookup",
            "lru_store",
            "raster_bytes",
            "lru_store_bounded",
        }
    ),
    "renderer/taxonomy_renderer_egl_vo.py": frozenset(
        {
            "_target_render_node",
            "_device_render_node",
            "_enumerate_egl_devices",
            "_get_preferred_device",
            "_open_device_display",
            "_create_egl_display",
            "_choose_egl_config",
            "_create_egl_surface",
            "_bind_egl_context",
            "_register_pyopengl_context",
        }
    ),
    "renderer/taxonomy_renderer_gl_vo.py": frozenset(
        {
            "shader_uniform_locations",
            "_quad_geometry_arrays",
            "_create_quad_buffers",
            "_draw_scene_layer",
            "_set_vbo_pointer",
        }
    ),
    "renderer/taxonomy_renderer_fbo_vo.py": frozenset(
        {
            "create_accum_fbo_pair",
            "run_accum_shader",
            "run_resolve_shader",
            "_compile_program",
        }
    ),
    "renderer/taxonomy_renderer_vo.py": frozenset(
        {
            "normalize",
            "look_at",
            "perspective",
            "translation",
            "scale",
            "rotation_xyz",
            "layer_model_matrix",
            "lerp_model_matrix",
            "blank_texture",
            "apply_mask_and_opacity",
            "resolve_layer_pixels",
            "_memoised_digest",
            "invalidate_digest_cache",
            "surface_cache_key",
        }
    ),
    "system/taxonomy_system_utility_vo.py": frozenset({"hosted_profile_enabled"}),
}


def _taxonomy_files(*suffixes: str) -> list[Path]:
    return sorted(
        path
        for path in SHARED_SRC.rglob("taxonomy_*.py")
        if path.name.endswith(suffixes)
    )


def _module_level_shape(path: Path) -> tuple[set[str], set[str]]:
    """Return the module-level function names and class names of one file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    functions = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    classes = {node.name for node in tree.body if isinstance(node, ast.ClassDef)}
    return functions, classes


def test_constant_taxonomy_files_hold_no_definitions() -> None:
    """A ``_constant`` file declares values: no function, no class, no logic."""
    checked = _taxonomy_files("_constant.py")
    assert checked, "no taxonomy constant files found — the glob is wrong"
    offenders = {
        str(path.relative_to(SHARED_SRC)): _module_level_shape(path)
        for path in checked
        if any(_module_level_shape(path))
    }
    assert not offenders, f"behaviour inside taxonomy constants: {offenders}"


def test_logging_taxonomy_path_holds_no_function_defs_or_classes() -> None:
    """X-A1: nothing in the logging path below the capability may be behaviour."""
    checked = [
        path
        for path in _taxonomy_files("_constant.py", "_vo.py")
        if path.name.startswith("taxonomy_logging_")
    ]
    assert [path.name for path in checked] == ["taxonomy_logging_constant.py"]
    for path in checked:
        functions, classes = _module_level_shape(path)
        assert not functions, f"{path.name} grew functions: {sorted(functions)}"
        assert not classes, f"{path.name} grew classes: {sorted(classes)}"


@pytest.mark.parametrize(
    "relative_path",
    sorted(KNOWN_TAXONOMY_HELPER_DEBT),
)
def test_taxonomy_helper_debt_has_neither_grown_nor_been_paid_down(
    relative_path: str,
) -> None:
    """The recorded § 12 helpers are exactly the ones still on disk.

    A new module-level ``def`` anywhere in a ``_vo`` file fails this lock, and so
    does deleting one: the list is a ratchet, not an exemption slip.
    """
    functions, _ = _module_level_shape(SHARED_SRC / relative_path)
    assert functions == set(KNOWN_TAXONOMY_HELPER_DEBT[relative_path])


def test_no_vo_file_outside_the_debt_list_holds_a_function() -> None:
    """Every other ``_vo`` file in shared Taxonomy is behaviour-free."""
    violations = {}
    for path in _taxonomy_files("_vo.py"):
        relative = str(path.relative_to(SHARED_SRC))
        functions, _ = _module_level_shape(path)
        if functions and relative not in KNOWN_TAXONOMY_HELPER_DEBT:
            violations[relative] = sorted(functions)
    assert not violations, f"new behaviour in a taxonomy _vo file: {violations}"
