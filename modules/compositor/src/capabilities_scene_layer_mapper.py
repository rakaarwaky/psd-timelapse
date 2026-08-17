"""Map PSD extraction artifacts into independent 2.5D scene layers."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image

from modules.compositor.src.capabilities_frame_composer import FrameComposer
from modules.compositor.src.capabilities_scene_reveal_texture import SceneRevealTextureBuilder
from modules.shared.src.animator.taxonomy_animator_constant import CANVAS_CENTER_X, CANVAS_CENTER_Y
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)


class PsdSceneLayerMapper:
    """Create renderer-ready scene layers from the canonical scripting manifest."""

    @staticmethod
    def map_layers(
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        canvas_size: tuple[int, int],
        texture_dir: Path,
    ) -> tuple[SceneLayer, ...]:
        texture_dir.mkdir(parents=True, exist_ok=True)
        canvas_width, canvas_height = canvas_size
        scene_layers: list[SceneLayer] = []
        for z_index, manifest_layer in enumerate(manifest_layers):
            name = str(manifest_layer.get("name", "")).split("\\x00", 1)[0]
            layer_data = layer_images.get(name)
            if layer_data is None:
                raise ValueError(f"Manifest layer {name!r} is missing from PSD")
            bounds, raw_image = layer_data
            if not isinstance(raw_image, Image.Image):
                raise TypeError(f"Layer {name!r} is not a Pillow image")
            image = raw_image.convert("RGBA")
            layer_id = str(manifest_layer.get("id", name))
            texture_path = texture_dir / f"{layer_id}.png"
            image.save(texture_path)
            left, top, right, bottom = (int(value) for value in bounds)
            center_x = (left + right) / 2.0
            center_y = (top + bottom) / 2.0
            kind = PsdSceneLayerMapper._kind_for_manifest(manifest_layer, z_index)
            scene_layers.append(
                SceneLayer(
                    layer_id=layer_id,
                    name=name,
                    kind=kind,
                    texture_path=str(texture_path),
                    transform=SceneTransform(
                        position=Vector3(
                            x=center_x - canvas_width / 2.0,
                            y=canvas_height / 2.0 - center_y,
                            z=float(z_index * 10),
                        )
                    ),
                    visible=True,
                )
            )
        return tuple(scene_layers)

    @staticmethod
    def map_frame(
        base_layers: Sequence[SceneLayer],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
    ) -> tuple[SceneLayer, ...]:
        """Apply one animator frame to immutable scene-layer definitions."""
        canvas_width, canvas_height = canvas_size
        manifest_by_id = {
            str(layer.get("id", "")): layer for layer in manifest_layers
        }
        mapped: list[SceneLayer] = []
        for layer in base_layers:
            manifest = manifest_by_id.get(layer.layer_id)
            if manifest is None:
                raise ValueError(f"Scene layer {layer.layer_id!r} is missing from manifest")
            visible_range = manifest.get("visible_range", [0, 0])
            if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
                raise ValueError("Manifest layer visible_range must contain two values")
            start_frame = int(visible_range[0])
            end_frame = int(visible_range[1])
            visible = start_frame <= frame_index <= end_frame
            animator_layer = animator_layers.get(layer.layer_id, {})
            if not isinstance(animator_layer, Mapping):
                raise TypeError(f"Animator layer {layer.layer_id!r} must be a mapping")
            keyframe = PsdSceneLayerMapper._keyframe(animator_layer, frame_index)
            position = layer.transform.position
            if keyframe is not None:
                x, y = PsdSceneLayerMapper._animator_position(keyframe, canvas_width, canvas_height)
                position = Vector3(x - canvas_width / 2.0, canvas_height / 2.0 - y, position.z)
                opacity = float(keyframe.get("opacity", layer.opacity))
            else:
                opacity = layer.opacity
            mapped.append(
                SceneLayer(
                    layer_id=layer.layer_id,
                    name=layer.name,
                    kind=layer.kind,
                    texture_path=layer.texture_path,
                    transform=SceneTransform(position=position, rotation=layer.transform.rotation, scale=layer.transform.scale),
                    opacity=max(0.0, min(1.0, opacity)),
                    blend_mode=layer.blend_mode,
                    mask_texture_path=layer.mask_texture_path,
                    visible=visible and layer.visible,
                )
            )
        return tuple(mapped)

    @staticmethod
    def map_frame_with_reveals(
        base_layers: Sequence[SceneLayer],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
        texture_dir: Path,
    ) -> tuple[SceneLayer, ...]:
        """Map transforms and materialize brush/clipping alpha for one frame."""
        mapped = list(PsdSceneLayerMapper.map_frame(base_layers, manifest_layers, animator_layers, frame_index, canvas_size))
        manifest_by_id = {str(item.get("id", "")): item for item in manifest_layers}
        silhouette = FrameComposer._find_silhouette_layer(layer_images, manifest_layers)
        for index, layer in enumerate(mapped):
            manifest = manifest_by_id[layer.layer_id]
            animator_layer = animator_layers.get(layer.layer_id, {})
            layer_data = layer_images.get(str(manifest.get("name", "")).split("\\x00", 1)[0])
            if layer_data is None or not isinstance(animator_layer, Mapping):
                continue
            raw_image = layer_data[1]
            if not isinstance(raw_image, Image.Image):
                raise TypeError(f"Layer {layer.name!r} is not a Pillow image")
            bbox = layer_data[0]
            keyframe = PsdSceneLayerMapper._keyframe(animator_layer, frame_index)
            x, y = PsdSceneLayerMapper._animator_position(keyframe, canvas_size[0], canvas_size[1]) if keyframe else (canvas_size[0] / 2.0, canvas_size[1] / 2.0)
            destination = (int(bbox[0] + x - canvas_size[0] / 2.0), int(bbox[1] + y - canvas_size[1] / 2.0))
            texture_path = SceneRevealTextureBuilder.write_layer_texture(layer.layer_id, raw_image, manifest, animator_layer, frame_index, silhouette, destination, texture_dir) if str(manifest.get("animation_type", "none")).lower() in {"brush", "drag"} else layer.texture_path
            mapped[index] = SceneLayer(layer.layer_id, layer.name, layer.kind, str(texture_path), layer.transform, layer.opacity, layer.blend_mode, layer.mask_texture_path, layer.visible)
        return tuple(mapped)

    @staticmethod
    def _animator_position(
        keyframe: Mapping[str, object], canvas_width: int, canvas_height: int
    ) -> tuple[float, float]:
        """Convert canonical animator coordinates into the imported PSD canvas."""
        x = float(keyframe.get("x", CANVAS_CENTER_X))
        y = float(keyframe.get("y", CANVAS_CENTER_Y))
        return x * canvas_width / (CANVAS_CENTER_X * 2.0), y * canvas_height / (CANVAS_CENTER_Y * 2.0)

    @staticmethod
    def _keyframe(animator_layer: Mapping[str, object], frame_index: int) -> Mapping[str, object] | None:
        raw_keyframes = animator_layer.get("motion_keyframes", [])
        if not isinstance(raw_keyframes, Sequence) or isinstance(raw_keyframes, (str, bytes)):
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

    @staticmethod
    def _kind_for_manifest(
        manifest_layer: Mapping[str, object], z_index: int
    ) -> SceneLayerKind:
        animation_type = str(manifest_layer.get("animation_type", "none")).lower()
        if z_index == 0 or animation_type == "none":
            return SceneLayerKind.MOCKUP if z_index == 0 else SceneLayerKind.CANVAS
        return SceneLayerKind.DESIGN


__all__ = ["PsdSceneLayerMapper"]
