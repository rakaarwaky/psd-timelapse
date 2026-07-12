"""
Tujuan:
    Memastikan compositor_protocol menjaga export contract yang dibutuhkan capability.

Masalah:
    Import runtime langsung dapat terganggu perubahan lintas package.

Solusi:
    Validasi protocol berbasis AST untuk __all__, simbol wajib, dan forbidden imports.
"""

import ast
from pathlib import Path

PROTOCOL_FILE = Path("src/core/_02_capabilities/_03_compositor/compositor_protocol.py")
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
    "visual": {
        "BlendMode",
        "Color",
        "Opacity",
        "RenderPass",
        "RenderPassType",
        "Resolution",
        "CompositingPlan",
        "FrameBuffer",
        "LayerStack",
    },
    "blend_utils": {
        "blend_to_dict",
        "get_blend_category",
        "get_blend_formula",
        "is_commutative",
        "BlendOperator",
    },
    "spatial": {
        "CompositeFrame",
        "CompositeLayer",
        "LayerType",
        "CoordinateSpace",
        "TransformMatrix",
        "TransformType",
        "Viewport",
        "BoundingBox",
    },
    "geometry": {
        "Alignment",
        "Angle",
        "PixelDimension",
        "Rect2D",
        "Scale2D",
        "Size",
        "Transform2D",
        "Vector2D",
    },
    "mask": {"Mask", "MaskType", "MaskDefinition", "RevealMask", "ActiveRevealMask"},
    "ports": {
        "ImageProcessingPort",
        "AssetProviderPort",
        "CompositorPort",
        "RendererPort",
        "VideoPort",
    },
    "entities": {
        "AnimatorEntity",
        "CameraEntity",
        "LayerEntity",
        "ViewportEntity",
        "WorldEntity",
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


class TestCompositorProtocolAstContract:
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


class TestCompositorProtocolNoInfrastructureImports:
    def test_no_infrastructure_imports(self) -> None:
        violations = _find_forbidden_imports(_parse_tree())
        assert not violations, f"Forbidden imports found: {violations}"
