"""Stateless construction of static workspace background and document canvas planes."""

from pathlib import Path

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    CANVAS_COLOR,
    PANEL_COLOR,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    Scale3,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)


def build_workspace_background_plane(
    texture_dir: Path, output_size: tuple[int, int]
) -> SceneLayer:
    """Build the opaque workspace background plane at z=-200."""
    image = Image.new("RGBA", output_size, PANEL_COLOR)
    texture_path = texture_dir / "photoshop-background.png"
    image.save(texture_path)
    return SceneLayer(
        layer_id="photoshop-workspace-background",
        name="Photoshop Workspace Background",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(texture_path),
        image_data=image,
        transform=SceneTransform(
            position=Vector3(0.0, 0.0, -200.0), scale=Scale3(1.0, 1.0, 1.0)
        ),
        visible=True,
    )


def build_document_canvas_plane(
    texture_dir: Path, output_size: tuple[int, int], canvas_scale: float
) -> SceneLayer:
    """Build the document canvas plane at z=-100."""
    image = Image.new("RGBA", output_size, CANVAS_COLOR)
    texture_path = texture_dir / "photoshop-canvas.png"
    image.save(texture_path)
    return SceneLayer(
        layer_id="document-canvas",
        name="Photoshop Document Canvas",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(texture_path),
        image_data=image,
        transform=SceneTransform(
            position=Vector3(0.0, 0.0, -100.0),
            scale=Scale3(canvas_scale, canvas_scale, 1.0),
        ),
        visible=True,
    )


__all__ = ["build_document_canvas_plane", "build_workspace_background_plane"]

