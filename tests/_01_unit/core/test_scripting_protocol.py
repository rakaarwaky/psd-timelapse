"""
Tujuan:
    Memastikan scripting_protocol punya export contract yang lengkap dan stabil.

Masalah:
    Import runtime lintas package dapat flaky ketika dependency package berubah.

Solusi:
    Verifikasi dilakukan berbasis AST: parse file, cek __all__, cek simbol wajib,
    dan pastikan tidak ada import infrastructure.
"""

import ast
from pathlib import Path

PROTOCOL_FILE = Path("src/core/_02_capabilities/_01_scripting/scripting_protocol.py")
FORBIDDEN_IMPORTS = {
    "infrastructure",
    "surfaces",
    "bootstrap",
    "boto3",
    "ffmpeg",
    "psycopg2",
    "redis",
    "sqlalchemy",
    "PIL",
    "cv2",
    "numpy",
    "cupy",
}
REQUIRED_EXPORTS = {
    "core_entities": {"CameraEntity", "LayerEntity", "ViewportEntity", "WorldEntity"},
    "animation": {"Action", "ActionHint", "SmartAction"},
    "narrative": {
        "DesignNarrative",
        "LayerClassification",
        "NarrativeDecision",
        "NarrativePerspective",
    },
    "config": {"EngineState", "RenderConfig", "ScriptDirectorConfig", "SystemConfig"},
    "timing": {
        "BRUSH_DURATION",
        "DEFAULT_ACTION_DURATION",
        "DRAG_DURATION",
        "FADE_DURATION",
        "HOLD_DURATION",
        "INTRO_DURATION",
        "OUTRO_DURATION",
    },
    "ports": {"CompositorPort", "GpuRendererPort", "ScriptingAgent", "VideoPort"},
}


def _parse_tree() -> ast.AST:
    return ast.parse(PROTOCOL_FILE.read_text(encoding="utf-8"))


def _extract_all_symbols(tree: ast.AST) -> set[str]:
    for node in tree.body:  # type: ignore[attr-defined]
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    if isinstance(node.value, ast.List):
                        return {
                            elt.value
                            for elt in node.value.elts
                            if isinstance(elt, ast.Constant)
                            and isinstance(elt.value, str)
                        }
    return set()


def _find_forbidden_imports(tree: ast.AST) -> list[str]:
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if any(token in alias.name for token in FORBIDDEN_IMPORTS):
                    violations.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if any(token in module for token in FORBIDDEN_IMPORTS):
                violations.append(module)
    return violations


class TestScriptingProtocolAstContract:
    def test_protocol_file_exists(self) -> None:
        assert PROTOCOL_FILE.exists()

    def test_protocol_file_parseable(self) -> None:
        _parse_tree()

    def test_all_exists_and_nontrivial(self) -> None:
        exports = _extract_all_symbols(_parse_tree())
        assert exports, "__all__ must exist"
        assert len(exports) >= 50, f"Expected >= 50 exports, got {len(exports)}"

    def test_required_export_groups(self) -> None:
        exports = _extract_all_symbols(_parse_tree())
        for group_name, names in REQUIRED_EXPORTS.items():
            missing = sorted(names - exports)
            assert not missing, f"Missing {group_name} exports: {missing}"


class TestScriptingProtocolNoInfrastructureImports:
    def test_no_infrastructure_imports(self) -> None:
        violations = _find_forbidden_imports(_parse_tree())
        assert not violations, f"Forbidden imports found: {violations}"
