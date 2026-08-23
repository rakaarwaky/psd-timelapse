"""Map PSD extraction artifacts into independent 2.5D design mockup planes."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_frame_composer import (
    apply_brush_reveal,
    clip_brush_to_silhouette,
    find_silhouette_layer,
    manifest_brush_progress,
    manifest_clip_progress,
)
from modules.compositor.src.utility_technical_rendering import (
    peek_texture,
    store_texture,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_design_mockup_protocol import (
    DesignMockupProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasMapping,
    Scale3,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    ScreenSpaceTransform,
    Vector3,
)

_REVEAL_CACHE: dict[tuple[str, float, float, tuple[int, int]], Image.Image] = {}


class DesignMockupTextureBuilder:
    """Build per-frame brush-reveal and silhouette-clipping textures for Design Mockup."""

    @staticmethod
    def write_layer_texture(
        layer_id: str,
        image: Image.Image,
        manifest_layer: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
        silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
        destination: tuple[int, int],
        texture_dir: Path,
    ) -> Path:
        animation_type = str(manifest_layer.get("animation_type", "none")).lower()
        progress = (
            manifest_brush_progress(animator_layer, frame_index)
            if animation_type == "brush"
            else 1.0
        )
        clip_progress = (
            manifest_clip_progress(manifest_layer, frame_index)
            if animation_type in {"brush", "drag"} and silhouette_layer is not None
            else 1.0
        )
        cache_key = (layer_id, round(progress, 3), round(clip_progress, 3), destination)
        if cache_key in _REVEAL_CACHE:
            rendered = _REVEAL_CACHE[cache_key]
        else:
            rendered = image.convert("RGBA")
            if animation_type == "brush":
                rendered = apply_brush_reveal(
                    rendered,
                    progress,
                    str(manifest_layer.get("motion", "vertical")),
                    str(manifest_layer.get("source_direction", "top")),
                    max(rendered.width, rendered.height) * 0.08,
                )
            if animation_type in {"brush", "drag"} and silhouette_layer is not None:
                rendered = clip_brush_to_silhouette(
                    rendered,
                    destination,
                    silhouette_layer,
                    clip_progress,
                    str(manifest_layer.get("motion", "vertical")),
                    str(manifest_layer.get("source_direction", "top")),
                )
            _REVEAL_CACHE[cache_key] = rendered

        texture_path = texture_dir / f"{layer_id}-{frame_index:06d}.png"
        store_texture(str(texture_path), rendered)
        return texture_path


class CapabilitiesDesignMockup(DesignMockupProtocol):
    """Create renderer-ready design mockup planes from the canonical scripting manifest."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(
        self,
        canvas_mapping: CanvasMappingProtocol,
        camera_projection: CameraProjectionProtocol,
    ) -> None:
        self._canvas_mapping = canvas_mapping
        self._camera_projection = camera_projection

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def infer_scene_space(
        self, layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]]
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        if not layer_images:
            raise ValueError("Cannot infer scene space without extracted layers")
        bounds = [
            tuple(int(value) for value in data[0]) for data in layer_images.values()
        ]
        left = min(item[0] for item in bounds)
        top = min(item[1] for item in bounds)
        right = max(item[2] for item in bounds)
        bottom = max(item[3] for item in bounds)
        return (right - left, bottom - top), (left, top)

    def map_layers(
        self,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
    ) -> Sequence[SceneLayer]:
        texture_dir.mkdir(parents=True, exist_ok=True)
        canvas_width, canvas_height = canvas_size
        origin_x, origin_y = scene_origin
        design_mockup_layers: list[SceneLayer] = []
        for z_index, manifest_layer in enumerate(manifest_layers):
            name = str(manifest_layer.get("name", "")).split("\x00", 1)[0]
            layer_data = layer_images.get(name)
            if layer_data is None:
                raise ValueError(f"Manifest layer {name!r} is missing from PSD")
            bounds, raw_image = layer_data
            if not isinstance(raw_image, Image.Image):
                raise TypeError(f"Layer {name!r} is not a Pillow image")
            image = raw_image.convert("RGBA")
            layer_id = str(manifest_layer.get("id", name))
            texture_path = texture_dir / f"{layer_id}.png"
            store_texture(str(texture_path), image)
            left, top, right, bottom = (int(value) for value in bounds)
            center_x = (left + right) / 2.0
            center_y = (top + bottom) / 2.0
            kind = self._kind_for_manifest(manifest_layer, z_index)
            design_mockup_layers.append(
                SceneLayer(
                    layer_id=layer_id,
                    name=name,
                    kind=kind,
                    texture_path=str(texture_path),
                    image_data=image,
                    transform=SceneTransform(
                        position=Vector3(
                            x=center_x - origin_x - canvas_width / 2.0,
                            y=canvas_height / 2.0 - (center_y - origin_y),
                            z=float(z_index * 10),
                        )
                    ),
                    visible=True,
                )
            )
        return tuple(design_mockup_layers)

    def adaptive_safe_zone_transform(
        self,
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        document_safe_rect: tuple[float, float, float, float],
        document_viewport: tuple[float, float, float, float],
    ) -> ScreenSpaceTransform:
        if not manifest_layers:
            raise ValueError(
                "Cannot calculate Design Mockup safe zone without manifest layers"
            )
        if tuple(float(value) for value in document_rect) != document_viewport:
            raise ValueError(
                "Design Mockup placement must use the Photoshop runtime document viewport"
            )
        mockup_manifest = next(
            (
                item
                for item in manifest_layers
                if str(item.get("animation_type", "none")).lower() == "none"
            ),
            manifest_layers[0],
        )
        mockup_name = str(mockup_manifest.get("name", "")).split("\x00", 1)[0]
        layer_data = layer_images.get(mockup_name)
        if layer_data is None:
            raise ValueError(f"Mockup layer {mockup_name!r} is missing from PSD")
        native_bounds, raw_image = layer_data
        if not isinstance(raw_image, Image.Image):
            raise TypeError(f"Mockup layer {mockup_name!r} is not a Pillow image")
        alpha_bbox = raw_image.getchannel("A").getbbox()
        if alpha_bbox is None:
            raise ValueError(
                f"Mockup layer {mockup_name!r} has no visible alpha pixels"
            )
        alpha_left, alpha_top, alpha_right, alpha_bottom = alpha_bbox
        source_bounds = (
            native_bounds[0] + alpha_left,
            native_bounds[1] + alpha_top,
            native_bounds[0] + alpha_right,
            native_bounds[1] + alpha_bottom,
        )
        extra_margin = max(24, round(output_size[0] * 0.04))
        safe_rect = (
            document_safe_rect[0] + extra_margin,
            document_safe_rect[1] + extra_margin,
            document_safe_rect[2] - extra_margin,
            document_safe_rect[3] - extra_margin,
        )
        if safe_rect[2] <= safe_rect[0] or safe_rect[3] <= safe_rect[1]:
            raise ValueError("Photoshop Design Mockup safe area is not large enough")
        return ScreenSpaceTransform.from_source_bounds(
            source_bounds, safe_rect, fit_factor=0.92
        )

    def generate_design_mockup(
        self,
        base_layers: Sequence[SceneLayer],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
        screen_transform: ScreenSpaceTransform,
        camera_state: CameraState,
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        mapping: CanvasMapping | None = None,
    ) -> Sequence[SceneLayer]:
        # Delegate mapping logic
        mapped = self._map_frame_with_reveals(
            base_layers,
            layer_images,
            manifest_layers,
            animator_layers,
            frame_index,
            canvas_size,
            texture_dir,
            scene_origin,
        )

        ui_scale = (
            mapping.ui_scale
            if mapping is not None
            else self._canvas_mapping.build_canvas_mapping(
                output_size,
                canvas_size,
                scene_origin,
            ).ui_scale
        )

        design_scene_scale = self._camera_projection.scene_scale_for_safe_zone(
            screen_transform.pixels_per_scene,
            ui_scale,
            camera_state,
        )
        scaled = self._scale_design_mockup_layers(mapped, design_scene_scale)

        anchors_by_z = {
            layer.transform.position.z: self._camera_projection.world_anchor_for_output_point(
                output_size,
                screen_transform.target_center,
                camera_state,
                layer.transform.position.z,
            )
            for layer in scaled
        }
        return self._anchor_layers(scaled, anchors_by_z)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesDesignMockup()"

    def _map_frame_with_reveals(
        self,
        base_layers: Sequence[SceneLayer],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
    ) -> Sequence[SceneLayer]:

        mapped = list(
            self._map_frame(
                base_layers,
                manifest_layers,
                animator_layers,
                frame_index,
                canvas_size,
            )
        )
        manifest_by_id = {str(item.get("id", "")): item for item in manifest_layers}
        silhouette = find_silhouette_layer(layer_images, manifest_layers)
        if silhouette is not None:
            silhouette_bbox, silhouette_image = silhouette
            silhouette = (
                (
                    silhouette_bbox[0] - scene_origin[0],
                    silhouette_bbox[1] - scene_origin[1],
                    silhouette_bbox[2] - scene_origin[0],
                    silhouette_bbox[3] - scene_origin[1],
                ),
                silhouette_image,
            )
        for index, layer in enumerate(mapped):
            manifest = manifest_by_id[layer.layer_id]
            animator_layer = animator_layers.get(layer.layer_id, {})
            layer_data = layer_images.get(
                str(manifest.get("name", "")).split("\x00", 1)[0]
            )
            if layer_data is None or not isinstance(animator_layer, Mapping):
                continue
            raw_image = layer_data[1]
            if not isinstance(raw_image, Image.Image):
                raise TypeError(f"Layer {layer.name!r} is not a Pillow image")
            bbox = layer_data[0]
            keyframe = self._keyframe(animator_layer, frame_index)
            delta_x, delta_y = (
                self._animator_delta(manifest, keyframe)
                if keyframe
                else (0.0, 0.0)
            )
            destination = (
                int(bbox[0] - scene_origin[0] + delta_x),
                int(bbox[1] - scene_origin[1] + delta_y),
            )

            animation_type = str(manifest.get("animation_type", "none")).lower()
            if animation_type in {"brush", "drag"}:
                texture_path = DesignMockupTextureBuilder.write_layer_texture(
                    layer.layer_id,
                    raw_image,
                    manifest,
                    animator_layer,
                    frame_index,
                    silhouette,
                    destination,
                    texture_dir,
                )
            else:
                texture_path = Path(layer.texture_path)

            image_data = peek_texture(str(texture_path))
            mapped[index] = SceneLayer(
                layer.layer_id,
                layer.name,
                layer.kind,
                str(texture_path),
                layer.transform,
                layer.opacity,
                layer.blend_mode,
                layer.mask_texture_path,
                layer.visible,
                image_data=image_data,
            )
        return tuple(mapped)

    def _map_frame(
        self,
        base_layers: Sequence[SceneLayer],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
    ) -> Sequence[SceneLayer]:
        del canvas_size
        manifest_by_id = {str(layer.get("id", "")): layer for layer in manifest_layers}
        mapped: list[SceneLayer] = []
        for layer in base_layers:
            manifest = manifest_by_id.get(layer.layer_id)
            if manifest is None:
                raise ValueError(
                    f"Design mockup plane {layer.layer_id!r} is missing from manifest"
                )
            visible_range = manifest.get("visible_range", [0, 0])
            if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
                raise ValueError("Manifest layer visible_range must contain two values")
            start_frame, end_frame = int(visible_range[0]), int(visible_range[1])
            visible = self._is_visible(manifest, start_frame, end_frame, frame_index)
            animator_layer = animator_layers.get(layer.layer_id, {})
            if not isinstance(animator_layer, Mapping):
                raise TypeError(f"Animator layer {layer.layer_id!r} must be a mapping")
            keyframe = self._keyframe(animator_layer, frame_index)
            position = layer.transform.position
            if keyframe is not None:
                delta_x, delta_y = self._animator_delta(manifest, keyframe)
                position = Vector3(
                    position.x + delta_x, position.y - delta_y, position.z
                )
                raw_opacity = keyframe.get("opacity", layer.opacity)
                opacity = (
                    float(raw_opacity)
                    if isinstance(raw_opacity, (int, float))
                    else layer.opacity
                )
            else:
                opacity = layer.opacity
            mapped.append(
                SceneLayer(
                    layer_id=layer.layer_id,
                    name=layer.name,
                    kind=layer.kind,
                    texture_path=layer.texture_path,
                    transform=SceneTransform(
                        position=position,
                        rotation=layer.transform.rotation,
                        scale=layer.transform.scale,
                    ),
                    opacity=max(0.0, min(1.0, opacity)),
                    blend_mode=layer.blend_mode,
                    mask_texture_path=layer.mask_texture_path,
                    visible=visible and layer.visible,
                )
            )
        return tuple(mapped)

    def _scale_design_mockup_layers(
        self, layers: Sequence[SceneLayer], scale: float
    ) -> Sequence[SceneLayer]:
        if scale <= 0.0:
            raise ValueError("Scene scale must be positive")
        return tuple(
            SceneLayer(
                layer_id=layer.layer_id,
                name=layer.name,
                kind=layer.kind,
                texture_path=layer.texture_path,
                transform=SceneTransform(
                    position=Vector3(
                        layer.transform.position.x * scale,
                        layer.transform.position.y * scale,
                        layer.transform.position.z,
                    ),
                    rotation=layer.transform.rotation,
                    scale=Scale3(
                        layer.transform.scale.x * scale,
                        layer.transform.scale.y * scale,
                        layer.transform.scale.z,
                    ),
                ),
                opacity=layer.opacity,
                blend_mode=layer.blend_mode,
                mask_texture_path=layer.mask_texture_path,
                visible=layer.visible,
            )
            for layer in layers
        )

    def _anchor_layers(
        self, layers: Sequence[SceneLayer], anchors_by_z: Mapping[float, Vector3]
    ) -> Sequence[SceneLayer]:
        anchored: list[SceneLayer] = []
        for layer in layers:
            anchor = anchors_by_z.get(layer.transform.position.z)
            if anchor is None:
                raise ValueError(
                    f"Missing camera anchor for layer depth {layer.transform.position.z}"
                )
            position = layer.transform.position
            anchored.append(
                SceneLayer(
                    layer_id=layer.layer_id,
                    name=layer.name,
                    kind=layer.kind,
                    texture_path=layer.texture_path,
                    transform=SceneTransform(
                        position=Vector3(
                            position.x + anchor.x, position.y + anchor.y, position.z
                        ),
                        rotation=layer.transform.rotation,
                        scale=layer.transform.scale,
                    ),
                    opacity=layer.opacity,
                    blend_mode=layer.blend_mode,
                    mask_texture_path=layer.mask_texture_path,
                    visible=layer.visible,
                )
            )
        return tuple(anchored)

    def _is_visible(
        self,
        manifest_layer: Mapping[str, object],
        start_frame: int,
        end_frame: int,
        frame_index: int,
    ) -> bool:
        hold_after_animation = manifest_layer.get("hold_after_animation", True)
        if not isinstance(hold_after_animation, bool):
            raise TypeError("Manifest hold_after_animation must be boolean")
        if hold_after_animation:
            return frame_index >= start_frame
        return start_frame <= frame_index <= end_frame

    def _animator_delta(
        self,
        manifest_layer: Mapping[str, object],
        keyframe: Mapping[str, object],
    ) -> tuple[float, float]:
        animation_type = str(manifest_layer.get("animation_type", "none")).lower()
        if animation_type != "drag":
            return (0.0, 0.0)
        bounds = manifest_layer.get("bounds", {})
        if isinstance(bounds, Mapping):
            center_x = float(bounds.get("x", 0.0)) + float(bounds.get("width", 0.0)) / 2.0
            center_y = float(bounds.get("y", 0.0)) + float(bounds.get("height", 0.0)) / 2.0
        else:
            center_x, center_y = 0.0, 0.0
        raw_x = keyframe.get("x", center_x)
        raw_y = keyframe.get("y", center_y)
        x = float(raw_x) if isinstance(raw_x, (int, float)) else center_x
        y = float(raw_y) if isinstance(raw_y, (int, float)) else center_y
        return (x - center_x, y - center_y)

    def _keyframe(
        self, animator_layer: Mapping[str, object], frame_index: int
    ) -> Mapping[str, object] | None:
        raw_keyframes = animator_layer.get("motion_keyframes", [])
        if not isinstance(raw_keyframes, Sequence) or isinstance(
            raw_keyframes, (str, bytes)
        ):
            raise TypeError("Animator motion_keyframes must be a sequence")
        selected: Mapping[str, object] | None = None
        for raw_keyframe in raw_keyframes:
            if not isinstance(raw_keyframe, Mapping):
                raise TypeError("Animator keyframe must be a mapping")
            if int(raw_keyframe.get("frame", 0)) <= frame_index:
                selected = raw_keyframe
            else:
                break
        return selected

    def _kind_for_manifest(
        self, manifest_layer: Mapping[str, object], z_index: int
    ) -> SceneLayerKind:
        animation_type = str(manifest_layer.get("animation_type", "none")).lower()
        if z_index == 0 or animation_type == "none":
            return SceneLayerKind.MOCKUP if z_index == 0 else SceneLayerKind.CANVAS
        return SceneLayerKind.DESIGN


__all__ = ["CapabilitiesDesignMockup", "DesignMockupTextureBuilder"]
