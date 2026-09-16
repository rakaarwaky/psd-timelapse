"""Map PSD extraction artifacts into independent 2.5D design mockup planes."""

from collections import OrderedDict
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_brush_reveal import (
    SilhouetteAlphaCache,
    apply_brush_reveal,
    clip_brush_to_silhouette,
    manifest_brush_progress,
    manifest_clip_progress,
)
from modules.compositor.src.utility_camera_framing import (
    anchor_scene_layers,
    scale_scene_layers,
    world_anchor_for_output_point,
)
from modules.compositor.src.utility_psd_loader import (
    find_silhouette_layer,
    load_psd_root_layers,
)
from modules.compositor.src.utility_texture_registry import (
    peek_texture,
    store_texture,
)
from modules.shared.src.compositor.contract_design_mockup_protocol import (
    DesignMockupProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    ANIMATED_TEXTURE_TYPES,
    DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH,
    REVEAL_CACHE_LIMIT,
    REVEAL_CACHE_MAX_BYTES,
    SAFE_ZONE_FIT_FACTOR,
    SAFE_ZONE_MARGIN_PX,
    SAFE_ZONE_MARGIN_RATIO,
    SCENE_DEPTH_STEP,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasMapping,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    ScreenSpaceTransform,
    Vector3,
    clean_layer_name,
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
    select_keyframe_at_frame,
    validate_visible_range,
)
from modules.shared.src.compositor.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)

# One revealed tile per (layer, reveal progress, clip progress, destination).
RevealCache = OrderedDict[tuple[str, float, float, tuple[int, int]], Image.Image]


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesDesignMockup(DesignMockupProtocol):
    """Create renderer-ready design mockup planes from the canonical scripting manifest."""

    def __init__(self) -> None:
        # Per-instance caches, not module globals: the rasters belong to the
        # capability that produced them, so a second container — a parallel
        # session or a test — can neither evict nor serve the first one's
        # entries. Both are bounded twice over (entry count and retained bytes),
        # because a cached tile is an image whose size follows the document and
        # the output resolution.
        self._reveal_cache: RevealCache = OrderedDict()
        self._silhouette_cache: SilhouetteAlphaCache = OrderedDict()

    # ─── Block 2: Public Contract ─────
    def infer_scene_space(
        self, layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]]
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Derive scene size and origin from extracted layer bounds."""
        # Step 1: Reject empty extraction results.
        if not layer_images:
            raise ValueError("Cannot infer scene space without extracted layers")
        # Step 2: Union the bounds of every extracted layer.
        left, top, right, bottom = self._union_bounds(layer_images)
        # Step 3: Return the scene size and its top-left origin.
        return (right - left, bottom - top), (left, top)

    def map_layers(
        self,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
    ) -> Sequence[SceneLayer]:
        """Create base scene layers from extracted mockup planes."""
        # Step 4: Ensure the texture output directory exists.
        texture_dir.mkdir(parents=True, exist_ok=True)
        # Step 5: Build one validated plane per manifest layer.
        return tuple(
            self._plane_layer(
                manifest_layer,
                z_index,
                layer_images,
                canvas_size,
                scene_origin,
                texture_dir,
            )
            for z_index, manifest_layer in enumerate(manifest_layers)
        )

    def adaptive_safe_zone_transform(
        self,
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        document_safe_rect: tuple[float, float, float, float],
        document_viewport: tuple[float, float, float, float],
    ) -> ScreenSpaceTransform:
        """Fit the extracted mockup alpha silhouette inside the Photoshop safe area."""
        # Step 6: Reject empty manifest layers.
        if not manifest_layers:
            raise ValueError(
                "Cannot calculate Design Mockup safe zone without manifest layers"
            )
        # Step 7: Validate the document viewport placement.
        self._validate_document_viewport(document_rect, document_viewport)
        # Step 8: Measure the mockup alpha footprint in native space.
        source_bounds = self._mockup_source_bounds(layer_images, manifest_layers)
        # Step 9: Shrink the document safe rect by the adaptive margin.
        safe_rect = self._inset_safe_rect(output_size, document_safe_rect)
        # Step 10: Fit the source bounds into the safe rect.
        return ScreenSpaceTransform.from_source_bounds(
            source_bounds, safe_rect, fit_factor=SAFE_ZONE_FIT_FACTOR
        )

    def generate_design_mockup(
        self, request: DesignMockupFrameRequest
    ) -> Sequence[SceneLayer]:
        """Build ordered, scaled, anchored, independent design mockup planes for one frame."""
        # Step 11: Map base planes with per-frame reveal textures.
        mapped = self._map_frame_with_reveals(request)
        # Step 12: Scale the planes into the safe-zone world scale, using the
        #          *canonical* camera so the design keeps a stable world size
        #          that the visible per-frame camera can actually zoom/pull-back.
        scaled = scale_scene_layers(mapped, self._design_scene_scale(request))
        # Step 13: Anchor every depth to the screen-space target center, again
        #          using the canonical camera.  Anchoring to the animated camera
        #          per-frame cancels the zoom (the plane world-scale compensates
        #          for the camera distance), leaving the artwork screen-locked.
        #          A canonical anchor keeps the design in the output frame while
        #          letting the camera's zoom/pan produce visible parallax.
        anchors_by_z = {
            layer.transform.position.z: world_anchor_for_output_point(
                request.output_size,
                request.screen_transform.target_center,
                self._reference_camera(request),
                layer.transform.position.z,
            )
            for layer in scaled
        }
        return anchor_scene_layers(scaled, anchors_by_z)

    def load_psd_root_layers(
        self, psd_path: Path
    ) -> dict[str, tuple[tuple[int, int, int, int], object]]:
        """Extract root layers and bounding boxes from a PSD document."""
        return load_psd_root_layers(psd_path)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesDesignMockup()"

    def _union_bounds(
        self, layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]]
    ) -> tuple[int, int, int, int]:
        """Return the union of every extracted layer bounding box."""
        corners = [
            tuple(int(value) for value in data[0]) for data in layer_images.values()
        ]
        lefts, tops, rights, bottoms = zip(*corners, strict=True)
        return min(lefts), min(tops), max(rights), max(bottoms)

    def _plane_layer(
        self,
        manifest_layer: Mapping[str, object],
        z_index: int,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        canvas_size: tuple[int, int],
        scene_origin: tuple[int, int],
        texture_dir: Path,
    ) -> SceneLayer:
        """Build one static scene plane centered on its native bounds."""
        name = clean_layer_name(manifest_layer.get("name", ""))
        layer_data = layer_images.get(name)
        if layer_data is None:
            raise ValueError(f"Manifest layer {name!r} is missing from PSD")
        layer_id = str(manifest_layer.get("id", name))
        image, texture_path = self._stored_plane_image(
            name, layer_id, layer_data, texture_dir
        )
        return SceneLayer(
            layer_id=layer_id,
            name=name,
            kind=self._kind_for_manifest(manifest_layer, z_index),
            texture_path=str(texture_path),
            image_data=image,
            transform=SceneTransform(
                position=self._scene_position(
                    layer_data[0], z_index, canvas_size, scene_origin
                )
            ),
            visible=True,
        )

    def _stored_plane_image(
        self,
        name: str,
        layer_id: str,
        layer_data: tuple[tuple[int, int, int, int], object],
        texture_dir: Path,
    ) -> tuple[Image.Image, Path]:
        """Validate a raw layer entry and persist its RGBA base texture."""
        raw_image = layer_data[1]
        if not isinstance(raw_image, Image.Image):
            raise TypeError(f"Layer {name!r} is not a Pillow image")
        image = raw_image.convert("RGBA")
        texture_path = texture_dir / f"{layer_id}.png"
        store_texture(str(texture_path), image)
        return image, texture_path

    def _scene_position(
        self,
        bounds: tuple[int, int, int, int],
        z_index: int,
        canvas_size: tuple[int, int],
        scene_origin: tuple[int, int],
    ) -> Vector3:
        """Convert native bounds into a centered scene-space position."""
        canvas_width, canvas_height = canvas_size
        origin_x, origin_y = scene_origin
        center_x = (int(bounds[0]) + int(bounds[2])) / 2.0
        center_y = (int(bounds[1]) + int(bounds[3])) / 2.0
        return Vector3(
            x=center_x - origin_x - canvas_width / 2.0,
            y=canvas_height / 2.0 - (center_y - origin_y),
            z=float(z_index * SCENE_DEPTH_STEP),
        )

    def _validate_document_viewport(
        self,
        document_rect: tuple[int, int, int, int],
        document_viewport: tuple[float, float, float, float],
    ) -> None:
        """Reject placements that do not use the Photoshop runtime viewport."""
        if tuple(float(value) for value in document_rect) != document_viewport:
            raise ValueError(
                "Design Mockup placement must use the Photoshop runtime document viewport"
            )

    def _mockup_source_bounds(
        self,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
    ) -> tuple[float, float, float, float]:
        """Union the static mockup layer's alpha bbox with its native offset."""
        manifest_layer = next(
            (item for item in manifest_layers if self._animation_type_of(item) == "none"),
            manifest_layers[0],
        )
        mockup_name = clean_layer_name(manifest_layer.get("name", ""))
        layer_data = layer_images.get(mockup_name)
        if layer_data is None:
            raise ValueError(f"Mockup layer {mockup_name!r} is missing from PSD")
        native_bounds, raw_image = layer_data
        alpha_left, alpha_top, alpha_right, alpha_bottom = self._visible_alpha_bbox(
            mockup_name, raw_image
        )
        return (
            float(native_bounds[0] + alpha_left),
            float(native_bounds[1] + alpha_top),
            float(native_bounds[0] + alpha_right),
            float(native_bounds[1] + alpha_bottom),
        )

    def _visible_alpha_bbox(
        self, mockup_name: str, raw_image: object
    ) -> tuple[int, int, int, int]:
        """Return the visible alpha bounding box of the mockup layer image."""
        if not isinstance(raw_image, Image.Image):
            raise TypeError(f"Mockup layer {mockup_name!r} is not a Pillow image")
        alpha_bbox = raw_image.getchannel("A").getbbox()
        if alpha_bbox is None:
            raise ValueError(
                f"Mockup layer {mockup_name!r} has no visible alpha pixels"
            )
        return alpha_bbox

    def _inset_safe_rect(
        self,
        output_size: tuple[int, int],
        document_safe_rect: tuple[float, float, float, float],
    ) -> tuple[float, float, float, float]:
        """Shrink the document safe rect by an output-proportional extra margin."""
        margin = max(
            SAFE_ZONE_MARGIN_PX, round(output_size[0] * SAFE_ZONE_MARGIN_RATIO)
        )
        safe_rect = (
            document_safe_rect[0] + margin,
            document_safe_rect[1] + margin,
            document_safe_rect[2] - margin,
            document_safe_rect[3] - margin,
        )
        if safe_rect[2] <= safe_rect[0] or safe_rect[3] <= safe_rect[1]:
            raise ValueError("Photoshop Design Mockup safe area is not large enough")
        return safe_rect

    def _design_scene_scale(self, request: DesignMockupFrameRequest) -> float:
        """Resolve the world scale that fits the scene inside the screen transform.

        Uses the canonical camera instead of the per-frame animated camera so the
        design keeps a stable world size.  The animated camera's zoom/pan then
        becomes a *visible* parallax cue rather than being cancelled by a matching
        per-frame world scale.  The canonical camera sits at the safe neutral
        distance with the default focal length, matching CanvasMapping defaults.
        """
        ref_camera = self._reference_camera(request)
        return request.mapping.safe_zone_world_scale(
            request.screen_transform.pixels_per_scene,
            ref_camera,
        )

    @staticmethod
    def _reference_camera(request: DesignMockupFrameRequest) -> CameraState:
        """Build the canonical, frame-independent camera used to size/anchor design planes.

        A stable anchor keeps the design inside the output safe zone while letting
        the visible per-frame camera move (zoom/pan) the artwork on screen.  This is
        the same camera the CanvasMapping references for its world scale, so the
        design neither drifts nor crops when the action camera pulls in for a close-up.
        """
        return CameraState(
            position=Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
            target=Vector3(0.0, 0.0, 0.0),
            focal_length=DEFAULT_FOCAL_LENGTH,
            near_clip=10.0,
            far_clip=40000.0,
        )

    def _map_frame_with_reveals(
        self, request: DesignMockupFrameRequest
    ) -> Sequence[SceneLayer]:
        """Map base planes for one frame and refresh animated reveal textures."""
        mapped = list(self._map_frame(request))
        manifest_by_id = {
            str(item.get("id", "")): item for item in request.manifest_layers
        }
        silhouette = self._scene_silhouette(request)
        for index, layer in enumerate(mapped):
            updated = self._revealed_plane_layer(
                request, layer, manifest_by_id[layer.layer_id], silhouette
            )
            if updated is not None:
                mapped[index] = updated
        return tuple(mapped)

    def _scene_silhouette(
        self, request: DesignMockupFrameRequest
    ) -> tuple[tuple[int, int, int, int], object] | None:
        """Shift the silhouette layer bounds into scene space."""
        silhouette = find_silhouette_layer(
            request.layer_images, request.manifest_layers
        )
        if silhouette is None:
            return None
        (left, top, right, bottom), silhouette_image = silhouette
        origin_x, origin_y = request.scene_origin
        return (
            (
                left - origin_x,
                top - origin_y,
                right - origin_x,
                bottom - origin_y,
            ),
            silhouette_image,
        )

    def _revealed_plane_layer(
        self,
        request: DesignMockupFrameRequest,
        layer: SceneLayer,
        manifest: Mapping[str, object],
        silhouette: tuple[tuple[int, int, int, int], object] | None,
    ) -> SceneLayer | None:
        """Rebuild one plane with its frame texture, or None when data is missing."""
        animator_layer = request.animator_layers.get(layer.layer_id, {})
        layer_data = request.layer_images.get(clean_layer_name(manifest.get("name", "")))
        if layer_data is None or not isinstance(animator_layer, Mapping):
            return None
        raw_image = self._validated_raw_image(layer.name, layer_data[1])
        keyframe = self._keyframe(animator_layer, request.frame_index)
        destination = self._plane_destination(
            layer_data[0],
            request.scene_origin,
            keyframe,
            manifest,
            request.mapping,
        )
        if self._animation_type_of(manifest) in ANIMATED_TEXTURE_TYPES:
            texture_path = self._render_layer_texture(
                request,
                raw_image,
                manifest,
                silhouette,
                destination,
            )
        else:
            texture_path = Path(layer.texture_path)
        return SceneLayer(
            layer.layer_id,
            layer.name,
            layer.kind,
            str(texture_path),
            layer.transform,
            layer.opacity,
            layer.blend_mode,
            layer.mask_texture_path,
            layer.visible,
            image_data=peek_texture(str(texture_path)),
        )

    def _validated_raw_image(self, name: str, raw_image: object) -> Image.Image:
        """Ensure the extracted layer payload is a Pillow image."""
        if not isinstance(raw_image, Image.Image):
            raise TypeError(f"Layer {name!r} is not a Pillow image")
        return raw_image

    def _plane_destination(
        self,
        bounds: tuple[int, int, int, int],
        scene_origin: tuple[int, int],
        keyframe: Mapping[str, object] | None,
        manifest: Mapping[str, object],
        mapping: CanvasMapping,
    ) -> tuple[int, int]:
        """Place the layer's native top-left inside the scene with motion applied."""
        delta_x, delta_y = (
            self._animator_delta(manifest, keyframe, mapping) if keyframe else (0.0, 0.0)
        )
        origin_x, origin_y = scene_origin
        return (
            int(bounds[0] - origin_x + delta_x),
            int(bounds[1] - origin_y + delta_y),
        )

    def _map_frame(self, request: DesignMockupFrameRequest) -> Sequence[SceneLayer]:
        """Apply visibility windows and motion deltas to the base planes."""
        manifest_by_id = {
            str(item.get("id", "")): item for item in request.manifest_layers
        }
        return tuple(
            self._base_plane_layer(layer, manifest_by_id, request)
            for layer in request.base_layers
        )

    def _base_plane_layer(
        self,
        layer: SceneLayer,
        manifest_by_id: Mapping[str, Mapping[str, object]],
        request: DesignMockupFrameRequest,
    ) -> SceneLayer:
        """Rebuild one base plane with its frame visibility and motion state."""
        manifest = manifest_by_id.get(layer.layer_id)
        if manifest is None:
            raise ValueError(
                f"Design mockup plane {layer.layer_id!r} is missing from manifest"
            )
        start_frame, end_frame = self._visible_range(manifest)
        visible = self._is_visible(
            manifest, start_frame, end_frame, request.frame_index
        )
        animator_layer = request.animator_layers.get(layer.layer_id, {})
        if not isinstance(animator_layer, Mapping):
            raise TypeError(f"Animator layer {layer.layer_id!r} must be a mapping")
        keyframe = self._keyframe(animator_layer, request.frame_index)
        position, opacity = self._keyframed_motion(layer, manifest, keyframe, request.mapping)
        return SceneLayer(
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

    def _visible_range(self, manifest: Mapping[str, object]) -> tuple[int, int]:
        """Read and validate the manifest layer's visible frame window."""
        validated = validate_visible_range(manifest.get("visible_range", [0, 0]))
        if validated is None:
            raise ValueError("Manifest layer visible_range must contain two values")
        return validated

    def _keyframed_motion(
        self,
        layer: SceneLayer,
        manifest: Mapping[str, object],
        keyframe: Mapping[str, object] | None,
        mapping: CanvasMapping,
    ) -> tuple[Vector3, float]:
        """Offset a plane by its drag keyframe and adopt the keyframe opacity."""
        position = layer.transform.position
        opacity = layer.opacity
        if keyframe is None:
            return position, opacity
        delta_x, delta_y = self._animator_delta(manifest, keyframe, mapping)
        raw_opacity = keyframe.get("opacity", opacity)
        if isinstance(raw_opacity, (int, float)):
            opacity = float(raw_opacity)
        return (
            Vector3(position.x + delta_x, position.y - delta_y, position.z),
            opacity,
        )

    def _is_visible(
        self,
        manifest_layer: Mapping[str, object],
        start_frame: int,
        end_frame: int,
        frame_index: int,
    ) -> bool:
        """Decide visibility using the hold-after-animation policy."""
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
        mapping: CanvasMapping,
    ) -> tuple[float, float]:
        """Return the motion displacement via the shared Canvas Mapping contract.

        PRD 2.4 (coordinate ownership): the px->scene formula lives solely on
        CanvasMapping.animator_keyframe_delta; this capability must not
        re-derive it (the drag-only gate lives there too).
        """
        return mapping.animator_keyframe_delta(keyframe, manifest_layer)

    def _validated_motion_keyframes(
        self, animator_layer: Mapping[str, object]
    ) -> Sequence[object]:
        """Return the validated motion keyframe sequence for one animator layer."""
        raw_keyframes = animator_layer.get("motion_keyframes", [])
        if not isinstance(raw_keyframes, Sequence) or isinstance(
            raw_keyframes, (str, bytes)
        ):
            raise TypeError("Animator motion_keyframes must be a sequence")
        return raw_keyframes

    def _keyframe(
        self, animator_layer: Mapping[str, object], frame_index: int
    ) -> Mapping[str, object] | None:
        """Select the latest animator keyframe at or before a frame."""
        raw_keyframes = self._validated_motion_keyframes(animator_layer)
        for raw_keyframe in raw_keyframes:
            if not isinstance(raw_keyframe, Mapping):
                raise TypeError("Animator keyframe must be a mapping")
        return select_keyframe_at_frame(raw_keyframes, frame_index)

    def _kind_for_manifest(
        self, manifest_layer: Mapping[str, object], z_index: int
    ) -> SceneLayerKind:
        """Classify a plane as mockup, canvas, or design artwork."""
        if z_index == 0 or self._animation_type_of(manifest_layer) == "none":
            return SceneLayerKind.MOCKUP if z_index == 0 else SceneLayerKind.CANVAS
        return SceneLayerKind.DESIGN

    def _animation_type_of(self, manifest_layer: Mapping[str, object]) -> str:
        """Return the lowercase animation type declared by a manifest layer."""
        return str(manifest_layer.get("animation_type", "none")).lower()

    def _brush_progress(
        self,
        manifest_layer: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
    ) -> float:
        """Return brush reveal progress, or full progress for non-brush layers."""
        if self._animation_type_of(manifest_layer) != "brush":
            return 1.0
        return manifest_brush_progress(animator_layer, frame_index)

    def _clip_progress(
        self,
        manifest_layer: Mapping[str, object],
        frame_index: int,
        has_silhouette: bool,
    ) -> float:
        """Return silhouette clip progress for animated layers with a silhouette."""
        if (
            self._animation_type_of(manifest_layer) in ANIMATED_TEXTURE_TYPES
            and has_silhouette
        ):
            return manifest_clip_progress(manifest_layer, frame_index)
        return 1.0

    def _render_layer_texture(
        self,
        request: DesignMockupFrameRequest,
        image: Image.Image,
        manifest_layer: Mapping[str, object],
        silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
        destination: tuple[int, int],
    ) -> Path:
        """Render and store the animated reveal texture for one layer frame."""
        layer_id = str(manifest_layer.get("id", ""))
        raw_animator = request.animator_layers.get(layer_id)
        animator_layer: Mapping[str, object] = (
            raw_animator if isinstance(raw_animator, Mapping) else {}
        )
        progress = self._brush_progress(
            manifest_layer, animator_layer, request.frame_index
        )
        clipped = self._clip_progress(
            manifest_layer, request.frame_index, silhouette_layer is not None
        )
        cache_key = (layer_id, round(progress, 3), round(clipped, 3), destination)
        rendered = lru_lookup(self._reveal_cache, cache_key)
        if rendered is None:
            rendered = self._apply_reveal_effects(
                image, manifest_layer, silhouette_layer, destination, progress, clipped
            )
            lru_store_bounded(
                self._reveal_cache,
                cache_key,
                rendered,
                REVEAL_CACHE_LIMIT,
                REVEAL_CACHE_MAX_BYTES,
                raster_bytes,
            )
        texture_path = request.texture_dir / f"{layer_id}-{request.frame_index:06d}.png"
        store_texture(str(texture_path), rendered)
        return texture_path

    def _apply_reveal_effects(
        self,
        image: Image.Image,
        manifest_layer: Mapping[str, object],
        silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
        destination: tuple[int, int],
        progress: float,
        clipped: float,
    ) -> Image.Image:
        """Apply directional brush reveal followed by silhouette clipping."""
        revealed = self._brush_reveal(image.convert("RGBA"), manifest_layer, progress)
        return self._silhouette_clip(
            revealed, manifest_layer, silhouette_layer, destination, clipped
        )

    def _brush_reveal(
        self,
        image: Image.Image,
        manifest_layer: Mapping[str, object],
        progress: float,
    ) -> Image.Image:
        """Reveal the layer along its motion direction while it animates as a brush."""
        if self._animation_type_of(manifest_layer) != "brush":
            return image
        return apply_brush_reveal(
            image,
            progress,
            str(manifest_layer.get("motion", "vertical")),
            str(manifest_layer.get("source_direction", "top")),
            max(image.width, image.height) * 0.08,
        )

    def _silhouette_clip(
        self,
        image: Image.Image,
        manifest_layer: Mapping[str, object],
        silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
        destination: tuple[int, int],
        clipped: float,
    ) -> Image.Image:
        """Clip the revealed layer against the mockup silhouette during brush or drag."""
        if (
            self._animation_type_of(manifest_layer) not in ANIMATED_TEXTURE_TYPES
            or silhouette_layer is None
        ):
            return image
        return clip_brush_to_silhouette(
            image,
            destination,
            silhouette_layer,
            clipped,
            str(manifest_layer.get("motion", "vertical")),
            str(manifest_layer.get("source_direction", "top")),
            self._silhouette_cache,
        )


__all__ = ["CapabilitiesDesignMockup"]
