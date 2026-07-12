"""
Tujuan:
    Memastikan rendering_protocol mempertahankan export contract domain yang lengkap.

Masalah:
    Import runtime lintas capability dapat rapuh saat package init berubah.

Solusi:
    Audit berbasis AST: parse file, validasi __all__, simbol wajib, dan larangan import infra.
"""

import ast
from pathlib import Path

PROTOCOL_FILE = Path("src/core/_02_capabilities/_04_rendering/rendering_protocol.py")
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
    "config": {
        "RenderConfig",
        "EngineState",
        "LayerRenderConfig",
        "ProducerConfig",
        "PipelineConfig",
        "PipelineState",
        "ProgressCallback",
        "MediaOutputPath",
        "RenderOrchestratorConfig",
    },
    "render_entities": {
        "LayerEntity",
        "CameraEntity",
        "AnimatorEntity",
        "ViewportEntity",
        "WorldEntity",
        "RenderConfigEntityBase",
        "OutputSpec",
        "RenderQualitySettings",
    },
    "dto": {
        "CodecConfig",
        "RenderConfigDTO",
        "RenderQuality",
        "RenderContext",
        "RenderRequestDTO",
    },
    "graphics_ports": {
        "CompositingBackend",
        "GpuRendererPort",
        "FrameData",
        "CompositorPort",
        "ImageLibraryPort",
        "ImageProcessingPort",
        "OverlayPort",
        "RendererPort",
        "RenderStrategyProtocol",
    },
    "media_ports": {
        "VideoPort",
        "ExrExportPort",
        "ExrCompression",
        "FrameOutputPort",
        "OutputFormat",
    },
    "system_ports": {
        "LoggerPort",
        "NullLogger",
        "DomainEvent",
        "NotificationPort",
        "NullNotifier",
        "TimePort",
    },
    "visual": {"BlendMode", "Color", "Opacity", "RenderPass", "Resolution"},
    "temporal": {
        "Duration",
        "FrameRate",
        "EasingCurve",
        "EasingType",
        "SequencingStrategy",
    },
}


def _parse_tree() -> ast.AST:
    return ast.parse(PROTOCOL_FILE.read_text(encoding="utf-8"))


def _extract_all_symbols(tree: ast.AST) -> set[str]:
    for node in tree.body:  # type: ignore[attr-defined]
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id == "__all__"
                    and isinstance(node.value, ast.List)
                ):
                    return {
                        elt.value
                        for elt in node.value.elts
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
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


class TestRenderingProtocolAstContract:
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


class TestRenderingProtocolNoInfrastructureImports:
    def test_no_infrastructure_imports(self) -> None:
        violations = _find_forbidden_imports(_parse_tree())
        assert not violations, f"Forbidden imports found: {violations}"
