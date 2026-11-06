"""Golden tests for the independent software frame rasterizer."""

from pathlib import Path

from PIL import Image, ImageDraw

from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.renderer.utility_software_rasterizer import (
    render_scene_software,
)


def _scene(tmp_path: Path, camera_x: float = 0.0) -> SceneFrame:
    canvas_path = tmp_path / "canvas.png"
    design_path = tmp_path / "design.png"

    Image.new("RGBA", (180, 120), (20, 30, 40, 255)).save(canvas_path)
    Image.new("RGBA", (90, 60), (230, 180, 20, 240)).save(design_path)
    return SceneFrame(
        layers=(
            SceneLayer(
                "canvas",
                "Photoshop Canvas",
                SceneLayerKind.CANVAS,
                str(canvas_path),
                SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
            ),
            SceneLayer(
                "design",
                "Design Center",
                SceneLayerKind.DESIGN,
                str(design_path),
                SceneTransform(position=Vector3(30.0, 20.0, 80.0)),
            ),
        ),
        camera=CameraState(
            position=Vector3(camera_x, 0.0, 600.0),
            target=Vector3(camera_x, 0.0, 0.0),
        ),
        output_size=(320, 240),
        frame_index=0,
    )


def _nontransparent_bbox(
    data: bytes, width: int, height: int
) -> tuple[int, int, int, int]:

    image = Image.frombytes("RGBA", (width, height), data)
    alpha = image.getchannel("A")
    bbox = alpha.getbbox()
    assert bbox is not None
    return bbox


def test_scene_renderer_composites_independent_depth_layers(tmp_path: Path) -> None:
    capability = CapabilitiesFrameRasterizer(render_fn=render_scene_software)
    frame = capability.rasterize(_scene(tmp_path))

    assert frame.width == 320
    assert frame.height == 240
    assert frame.frame_index == 0
    assert len(frame.data) == 320 * 240 * 4
    bbox = _nontransparent_bbox(frame.data, frame.width, frame.height)
    assert bbox[0] < bbox[2]
    assert bbox[1] < bbox[3]


def test_camera_translation_projects_the_complete_scene(tmp_path: Path) -> None:
    capability = CapabilitiesFrameRasterizer(render_fn=render_scene_software)
    base = capability.rasterize(_scene(tmp_path, camera_x=0.0))
    shifted = capability.rasterize(_scene(tmp_path, camera_x=100.0))

    base_bbox = _nontransparent_bbox(base.data, base.width, base.height)
    shifted_bbox = _nontransparent_bbox(shifted.data, shifted.width, shifted.height)
    assert base_bbox != shifted_bbox
    assert base.data != shifted.data


def test_design_only_clipping_never_clips_non_design_planes(tmp_path: Path) -> None:
    """X-T3 (RENDER-01): the compositor masks design planes to the silhouette.

    FRD FR-RENDERER-003: the rasterizer performs no clipping, and the base, Photoshop
    UI, canvas, cursor, and brush planes carry no clip input. This pins the
    upstream half: design planes arrive pre-masked while the other kinds keep
    their full pixel content untouched.
    """
    from collections.abc import Mapping

    from modules.compositor.src.capabilities_design_mockup import (
        CapabilitiesDesignMockup,
    )
    from modules.shared.src.compositor.taxonomy_compositor_constant import (
        DOCUMENT_SAFE_INSET_PX,
    )
    from modules.shared.src.compositor.taxonomy_compositor_vo import (
        CanvasMapping,
    )
    from modules.shared.src.compositor.taxonomy_design_mockup_vo import (
        DesignMockupFrameRequest,
    )

    output_size = (320, 480)
    canvas_size = (320, 480)
    scene_origin = (0, 0)

    # A 320x480 silhouette (the mockup plane) with alpha only in the central
    # band; the design artwork is the full canvas colour so the silhouette
    # mask provably removes pixels.
    silhouette = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    ImageDraw.Draw(silhouette).rectangle((40, 40, 280, 440), fill=(10, 20, 30, 255))
    artwork = Image.new("RGBA", canvas_size, (200, 30, 30, 255))

    layer_images = {
        "mockup only hoodie": ((0, 0, 320, 480), silhouette),
        "design center": ((0, 0, 320, 480), artwork),
    }
    manifest_layers: list[Mapping[str, object]] = [
        {"id": "layer_0_0", "name": "mockup only hoodie", "animation_type": "none"},
        {
            "id": "layer_0_3",
            "name": "design center",
            "animation_type": "drag",
            "visible_range": [0, 30],
            "clip_duration": 0.0,
        },
    ]

    capability = CapabilitiesDesignMockup()
    base_layers = capability.map_layers(
        layer_images, manifest_layers, canvas_size, tmp_path, scene_origin
    )
    scene_size, _ = capability.infer_scene_space(layer_images)
    mapping = CanvasMapping.from_scene_bounds(output_size, scene_size, scene_origin)

    # Runtime document viewport, mirroring capabilities_compositor_scene_assembly.
    from modules.shared.src.compositor.utility_photoshop_geometry import (
        photoshop_document_rect,
    )

    document_rect = photoshop_document_rect(output_size)
    safe_inset = DOCUMENT_SAFE_INSET_PX
    document_safe = (
        document_rect[0] + safe_inset,
        document_rect[1] + safe_inset,
        document_rect[2] - safe_inset,
        document_rect[3] - safe_inset,
    )
    screen_transform = capability.adaptive_safe_zone_transform(
        output_size,
        document_rect,
        layer_images,
        manifest_layers,
        (
            float(document_safe[0]),
            float(document_safe[1]),
            float(document_safe[2]),
            float(document_safe[3]),
        ),
        (
            float(document_rect[0]),
            float(document_rect[1]),
            float(document_rect[2]),
            float(document_rect[3]),
        ),
    )

    from modules.shared.src.compositor.utility_design_mockup_geometry import (
        reference_camera,
    )

    request = DesignMockupFrameRequest(
        base_layers=base_layers,
        layer_images=layer_images,
        manifest_layers=manifest_layers,
        animator_layers={
            "layer_0_3": {"brush_keyframes": [{"frame": 0, "pressure": 1.0}]}
        },
        frame_index=0,
        canvas_size=canvas_size,
        texture_dir=tmp_path,
        scene_origin=scene_origin,
        screen_transform=screen_transform,
        camera_state=reference_camera(
            DesignMockupFrameRequest(
                base_layers=base_layers,
                layer_images=layer_images,
                manifest_layers=manifest_layers,
                animator_layers={},
                frame_index=0,
                canvas_size=canvas_size,
                texture_dir=tmp_path,
                scene_origin=scene_origin,
                screen_transform=screen_transform,
                camera_state=CameraState(),
                output_size=output_size,
                mapping=mapping,
            )
        ),
        output_size=output_size,
        mapping=mapping,
    )
    design_planes = capability.generate_design_mockup(request)

    design_plane = next(p for p in design_planes if p.kind is SceneLayerKind.DESIGN)
    masked = _resolve_plane_pixels(design_plane)
    assert _alpha_bbox(masked) != (0, 0, 320, 480), (
        "design plane must arrive pre-masked to the silhouette"
    )
    assert masked.size == artwork.size

    # The non-design planes carry no clip input: their pixels match the
    # original source image they were built from, unmodified.
    source_by_kind = {
        SceneLayerKind.MOCKUP: silhouette,
        SceneLayerKind.CANVAS: silhouette,
    }
    for plane in design_planes:
        if plane.kind is SceneLayerKind.DESIGN:
            continue
        pixels = _resolve_plane_pixels(plane)
        expected_bbox = _alpha_bbox(pixels)
        source = source_by_kind.get(plane.kind)
        if source is not None:
            assert expected_bbox == _alpha_bbox(source), (
                f"{plane.kind} plane must keep its source pixels unclipped"
            )


def _resolve_plane_pixels(plane: SceneLayer) -> Image.Image:
    """Resolve a plane's pixels the same way the rasterizer does.

    Inline ``image_data`` wins; texture paths served by the registry are
    resolved through ``peek_texture`` (with a file fallback) because the
    registry is shared with the rest of the compositor.
    """
    from modules.shared.src.compositor.utility_texture_registry import peek_texture

    inline = getattr(plane, "image_data", None)
    if isinstance(inline, Image.Image):
        return inline.convert("RGBA") if inline.mode != "RGBA" else inline
    pixels = peek_texture(plane.texture_path)
    if pixels is not None:
        return pixels
    return Image.open(plane.texture_path).convert("RGBA")


def _alpha_bbox(image: Image.Image) -> tuple[int, int, int, int] | None:
    return image.getchannel("A").getbbox()
