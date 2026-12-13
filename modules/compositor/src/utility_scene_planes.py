"""Stateless construction of static workspace background and document canvas planes."""

from pathlib import Path

from PIL import Image

from modules.compositor.src.taxonomy_compositor_constant import (
    BACKGROUND_COLORS,
    CANVAS_COLOR,
    PANEL_COLOR,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    Scale3,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)


def resolve_background_color(
    background: str | None = None,
) -> tuple[int, int, int, int]:
    """Resolve a named background preset to its RGBA fill color."""
    if background is None:
        return PANEL_COLOR
    normalized = background.strip().lower()
    if normalized not in BACKGROUND_COLORS:
        raise ValueError(
            f"Unknown background color {background!r}; expected one of "
            f"{', '.join(sorted(BACKGROUND_COLORS))}"
        )
    return BACKGROUND_COLORS[normalized]


def build_workspace_background_plane(
    texture_dir: Path,
    output_size: tuple[int, int],
    background_color: tuple[int, int, int, int] = PANEL_COLOR,
) -> SceneLayer:
    """Build the opaque workspace background plane at z=-200."""
    image = Image.new("RGBA", output_size, background_color)
    texture_path = texture_dir / "workspace-background.png"
    image.save(texture_path)
    return SceneLayer(
        layer_id="workspace-background",
        name="Workspace Background",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(texture_path),
        image_data=image,
        transform=SceneTransform(
            position=Vector3(0.0, 0.0, -200.0), scale=Scale3(1.0, 1.0, 1.0)
        ),
        visible=True,
    )


def build_document_canvas_plane(
    texture_dir: Path,
    output_size: tuple[int, int],
    canvas_scale: float,
    background_color: tuple[int, int, int, int] = CANVAS_COLOR,
) -> SceneLayer:
    """Build the document canvas plane at z=-100."""
    image = Image.new("RGBA", output_size, background_color)
    texture_path = texture_dir / "document-canvas.png"
    image.save(texture_path)
    return SceneLayer(
        layer_id="document-canvas",
        name="Document Canvas",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(texture_path),
        image_data=image,
        transform=SceneTransform(
            position=Vector3(0.0, 0.0, -100.0),
            scale=Scale3(canvas_scale, canvas_scale, 1.0),
        ),
        visible=True,
    )


__all__ = [
    "build_document_canvas_plane",
    "build_workspace_background_plane",
    "resolve_background_color",
]
