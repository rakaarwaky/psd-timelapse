"""Map PSD extraction artifacts into independent 2.5D design mockup planes."""

from collections import OrderedDict
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image

from modules.compositor.src.contract_compositor_protocol import (
    IDesignMockupProtocol,
)
from modules.compositor.src.taxonomy_compositor_cache_vo import (
    animation_type_of,
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
    validate_visible_range,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    ANIMATED_TEXTURE_TYPES,
    REVEAL_CACHE_LIMIT,
    REVEAL_CACHE_MAX_BYTES,
    SAFE_ZONE_FIT_FACTOR,
    SAFE_ZONE_MARGIN_PX,
    SAFE_ZONE_MARGIN_RATIO,
    SCENE_DEPTH_STEP,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    RootLayerRecord,
    ScreenSpaceTransform,
    clean_layer_name,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    EMPTY_KEYFRAME_INDEX,
    DesignMockupFrameRequest,
    MotionKeyframeIndex,
    keyframe_from_index,
    validated_motion_keyframe_index,
)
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
    peek_texture_shared,
    store_texture,
)
from modules.shared.src.utility_common_layer_name import is_fx_layer

# One revealed tile per (layer, reveal progress, clip progress, destination).
RevealCache = OrderedDict[tuple[str, float, float, tuple[int, int]], Image.Image]




# ─── Inlined from utility_design_mockup_geometry ───

def union_layer_bounds(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
) -> tuple[int, int, int, int]:
    """Return the union of every extracted layer bounding box."""
    corners = [tuple(int(value) for value in data[0]) for data in layer_images.values()]
    lefts, tops, rights, bottoms = zip(*corners, strict=True)
    return min(lefts), min(tops), max(rights), max(bottoms)


def scene_position_for_bounds(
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


def validate_document_viewport(
    document_rect: tuple[int, int, int, int],
    document_viewport: tuple[float, float, float, float],
) -> None:
    """Reject placements that do not use the Photoshop runtime viewport."""
    if tuple(float(value) for value in document_rect) != document_viewport:
        raise ValueError(
            "Design Mockup placement must use the Photoshop runtime document viewport"
        )


def visible_alpha_bbox(
    mockup_name: str, raw_image: object
) -> tuple[int, int, int, int]:
    """Return the visible alpha bounding box of the mockup layer image."""
    if not isinstance(raw_image, Image.Image):
        raise TypeError(f"Mockup layer {mockup_name!r} is not a Pillow image")
    alpha_bbox = raw_image.getchannel("A").getbbox()
    if alpha_bbox is None:
        raise ValueError(f"Mockup layer {mockup_name!r} has no visible alpha pixels")
    return alpha_bbox


def mockup_source_bounds(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
) -> tuple[float, float, float, float]:
    """Union the static mockup layer's alpha bbox with its native offset."""
    manifest_layer = next(
        (item for item in manifest_layers if animation_type_of(item) == "none"),
        manifest_layers[0],
    )
    layer_id = str(manifest_layer.get("id", ""))
    layer_data = layer_images.get(layer_id)
    if layer_data is None or manifest_layer.get("visible", True) is False:
        # A missing or hidden mockup layer has no pixels to bound; the safe
        # zone fits the remaining extracted artwork instead of failing.
        raise ValueError(f"Mockup layer {layer_id!r} is missing from PSD")
    native_bounds, payload = layer_data
    raw_image = payload.image if hasattr(payload, "image") else payload
    alpha_left, alpha_top, alpha_right, alpha_bottom = visible_alpha_bbox(
        layer_id, raw_image
    )
    return (
        float(native_bounds[0] + alpha_left),
        float(native_bounds[1] + alpha_top),
        float(native_bounds[0] + alpha_right),
        float(native_bounds[1] + alpha_bottom),
    )


def inset_safe_rect(
    output_size: tuple[int, int],
    document_safe_rect: tuple[float, float, float, float],
) -> tuple[float, float, float, float]:
    """Shrink the document safe rect by an output-proportional extra margin."""
    margin = max(SAFE_ZONE_MARGIN_PX, round(output_size[0] * SAFE_ZONE_MARGIN_RATIO))
    safe_rect = (
        document_safe_rect[0] + margin,
        document_safe_rect[1] + margin,
        document_safe_rect[2] - margin,
        document_safe_rect[3] - margin,
    )
    if safe_rect[2] <= safe_rect[0] or safe_rect[3] <= safe_rect[1]:
        raise ValueError("Photoshop Design Mockup safe area is not large enough")
    return safe_rect


def reference_camera(request: DesignMockupFrameRequest) -> CameraState:
    """Build the canonical, frame-independent camera used to size/anchor design planes.

    A stable anchor keeps the design inside the output safe zone while letting
    the visible per-frame camera move (zoom/pan) the artwork on screen.  This is
    the same camera the CanvasMapping references for its world scale, so the
    design neither drifts nor crops when the action camera pulls in for a close-up.
    """
    return CameraState.canonical(far_clip=40000.0)


def design_scene_scale(request: DesignMockupFrameRequest) -> float:
    """Resolve the world scale that fits the scene inside the screen transform.

    Uses the canonical camera instead of the per-frame animated camera so the
    design keeps a stable world size.  The animated camera's zoom/pan then
    becomes a *visible* parallax cue rather than being cancelled by a matching
    per-frame world scale.  The canonical camera sits at the safe neutral
    distance with the default focal length, matching CanvasMapping defaults.
    """
    return request.mapping.safe_zone_world_scale(
        request.screen_transform.pixels_per_scene,
        reference_camera(request),
    )

# ─── Inlined from utility_design_mockup_motion ───

def manifest_visible_range(manifest_layer: Mapping[str, object]) -> tuple[int, int]:
    """Read and validate the manifest layer's visible frame window."""
    validated = validate_visible_range(manifest_layer.get("visible_range", [0, 0]))
    if validated is None:
        raise ValueError("Manifest layer visible_range must contain two values")
    return validated


def is_visible_at(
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


def keyframe_at(
    animator_layer: Mapping[str, object], frame_index: int
) -> Mapping[str, object] | None:
    """Select the latest animator keyframe at or before a frame."""
    return keyframe_from_index(
        validated_motion_keyframe_index(animator_layer), frame_index
    )


def animator_delta(
    manifest_layer: Mapping[str, object],
    keyframe: Mapping[str, object],
    mapping: CanvasMapping,
) -> tuple[float, float]:
    """Return the motion displacement via the shared Canvas Mapping contract."""
    return mapping.animator_keyframe_delta(keyframe, manifest_layer)


def keyframed_motion(
    layer: SceneLayer,
    manifest_layer: Mapping[str, object],
    keyframe: Mapping[str, object] | None,
    mapping: CanvasMapping,
) -> tuple[Vector3, float]:
    """Offset a plane by its drag keyframe and adopt the keyframe opacity."""
    position = layer.transform.position
    opacity = layer.opacity
    if keyframe is None:
        return position, opacity
    delta_x, delta_y = animator_delta(manifest_layer, keyframe, mapping)
    raw_opacity = keyframe.get("opacity", opacity)
    if isinstance(raw_opacity, (int, float)):
        opacity = float(raw_opacity)
    return (
        Vector3(position.x + delta_x, position.y - delta_y, position.z),
        opacity,
    )


def plane_destination(
    bounds: tuple[int, int, int, int],
    scene_origin: tuple[int, int],
    keyframe: Mapping[str, object] | None,
    manifest_layer: Mapping[str, object],
    mapping: CanvasMapping,
) -> tuple[int, int]:
    """Place the layer's native top-left inside the scene with motion applied."""
    delta_x, delta_y = (
        animator_delta(manifest_layer, keyframe, mapping) if keyframe else (0.0, 0.0)
    )
    origin_x, origin_y = scene_origin
    return (
        int(bounds[0] - origin_x + delta_x),
        int(bounds[1] - origin_y + delta_y),
    )


def scene_layer_kind(
    manifest_layer: Mapping[str, object], z_index: int
) -> SceneLayerKind:
    """Classify a plane as mockup, canvas, or design artwork.

    Animated (brush/drag) layers are design artwork: they reveal or drag the
    base artwork, so the renderer must clip them to the mockup silhouette
    even though they share the base depth plane after z-snapping.
    """
    if animation_type_of(manifest_layer) in ("brush", "drag"):
        return SceneLayerKind.DESIGN
    if z_index == 0:
        return SceneLayerKind.MOCKUP
    return SceneLayerKind.CANVAS


# ─── Block 1: Module Declaration ───
class CapabilitiesDesignMockup(IDesignMockupProtocol):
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
        # Scene-scoped motion-keyframe indexes (validated once per scene, not
        # once per layer per frame). The source mapping is the scene's
        # animator_layers object — identity gates the rebuild, so a new scene
        # revalidates while every frame of the current (immutable) scene
        # reuses the same indexes.
        self._motion_index_source: Mapping[str, object] | None = None
        self._motion_index_cache: dict[str, MotionKeyframeIndex] | None = None
        # LRU eviction is based on age, not scene identity. Reset these caches
        # when a long-lived capability starts serving a different document.
        self._active_scene_id: int | None = None

    # ─── Block 2: Module Contract ───
    def infer_scene_space(
        self, layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]]
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Derive scene size and origin from extracted layer bounds."""
        # Step 1: Reject empty extraction results.
        if not layer_images:
            raise ValueError("Cannot infer scene space without extracted layers")
        # Step 2: Union the bounds of every extracted layer.
        left, top, right, bottom = union_layer_bounds(layer_images)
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
        # Step 3.5: Drop another document's rasters before this scene writes.
        self._reset_caches_for_scene(manifest_layers, layer_images)
        # Step 4: Ensure the texture output directory exists.
        texture_dir.mkdir(parents=True, exist_ok=True)
        # Step 5: FX layers are Photoshop layer effects; they composite on the
        # base layer's content, so they share the base plane's depth. The base
        # is the first non-FX static layer (z=0 in practice). Snapping every
        # FX layer to that z keeps them on one perspective plane, so the
        # per-depth anchor+scale in generate_design_mockup lands them exactly
        # over the base instead of displacing them onto their own depth.
        base_z = self._base_plane_z_index(manifest_layers)
        # Step 6: Build one validated plane per manifest layer.
        return tuple(
            self._plane_layer(
                manifest_layer,
                self._plane_z_index(manifest_layer, z_index, base_z),
                layer_images,
                canvas_size,
                scene_origin,
                texture_dir,
            )
            for z_index, manifest_layer in enumerate(manifest_layers)
        )

    @staticmethod
    def _base_plane_z_index(
        manifest_layers: Sequence[Mapping[str, object]],
    ) -> int:
        """Return the z-index of the base (lowest, non-FX, static) layer.

        FX layers snap onto this plane so they anchor and scale with the base
        artwork rather than floating at their own depth. Falls back to 0 when
        the document carries no non-FX static layer.
        """
        for z_index, manifest_layer in enumerate(manifest_layers):
            if is_fx_layer(str(manifest_layer.get("name", ""))):
                continue
            if animation_type_of(manifest_layer) == "none" and manifest_layer.get(
                "visible", True
            ) is not False:
                return z_index
        return 0

    @staticmethod
    def _plane_z_index(
        manifest_layer: Mapping[str, object], z_index: int, base_z: int
    ) -> int:
        """Depth plane for one layer: FX and animated layers share the base plane.

        FX layers are Photoshop layer effects that composite on the base
        layer's content. Animated layers (brush/drag) reveal or move on top
        of the base artwork, so they must stay on the same perspective plane
        as the base to avoid spatial displacement (the 2.5D "double image").
        """
        if is_fx_layer(str(manifest_layer.get("name", ""))):
            return base_z
        anim_type = animation_type_of(manifest_layer)
        if anim_type in ("brush", "drag"):
            return base_z
        return z_index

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
        validate_document_viewport(document_rect, document_viewport)
        # Step 8: Measure the mockup alpha footprint in native space.
        source_bounds = mockup_source_bounds(layer_images, manifest_layers)
        # Step 9: Shrink the document safe rect by the adaptive margin.
        safe_rect = inset_safe_rect(output_size, document_safe_rect)
        # Step 10: Fit the source bounds into the safe rect.
        return ScreenSpaceTransform.from_source_bounds(
            source_bounds, safe_rect, fit_factor=SAFE_ZONE_FIT_FACTOR
        )

    def generate_design_mockup(
        self, request: DesignMockupFrameRequest
    ) -> Sequence[SceneLayer]:
        """Build ordered, scaled, anchored, independent design mockup planes for one frame."""
        # Step 10.5: Drop another document's rasters before this scene writes.
        self._reset_caches_for_scene(request.manifest_layers, request.layer_images)
        # Step 11: Map base planes with per-frame reveal textures.
        mapped = self._map_frame_with_reveals(request)
        # Step 12: Scale the planes into the safe-zone world scale, using the
        #          *canonical* camera so the design keeps a stable world size
        #          that the visible per-frame camera can actually zoom/pull-back.
        scaled = scale_scene_layers(mapped, design_scene_scale(request))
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
                reference_camera(request),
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

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return "CapabilitiesDesignMockup()"

    def _scene_identity(
        self,
        manifest_layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    ) -> int:
        """Return one stable token for the document the request carries.

        Two successive documents that share a layer id still differ in their
        extracted pixels, so the token mixes the manifest id set with the
        source-image identity each extraction produced (review/3 BE-005).
        """
        ids = tuple(sorted(str(layer.get("id", "")) for layer in manifest_layers))
        image_ids = tuple(
            sorted(
                id(
                    payload[1].image
                    if isinstance(payload[1], RootLayerRecord)
                    else payload[1]
                )
                for payload in layer_images.values()
            )
        )
        return hash((ids, image_ids))

    def _reset_caches_for_scene(
        self,
        manifest_layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    ) -> None:
        """Clear the rasters when the request's document identity changes."""
        scene_id = self._scene_identity(manifest_layers, layer_images)
        if scene_id != self._active_scene_id:
            self._reveal_cache.clear()
            self._silhouette_cache.clear()
            self._active_scene_id = scene_id

    def _plane_layer(
        self,
        manifest_layer: Mapping[str, object],
        z_index: int,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        canvas_size: tuple[int, int],
        scene_origin: tuple[int, int],
        texture_dir: Path,
    ) -> SceneLayer:
        """Build one static scene plane centered on its native bounds.

        A manifest layer flagged ``visible: false`` is a hidden source layer:
        it keeps a plane in the scene graph (so indexing stays stable) but the
        plane is invisible, and it never trips preparation over a missing
        extraction (review/3 BE-004).
        """
        layer_id = str(manifest_layer.get("id", ""))
        layer_data = layer_images.get(layer_id)
        name = clean_layer_name(manifest_layer.get("name", ""))
        if layer_data is None:
            if manifest_layer.get("visible", True) is False:
                return SceneLayer(
                    layer_id=layer_id,
                    name=name,
                    kind=scene_layer_kind(manifest_layer, z_index),
                    texture_path="",
                    visible=False,
                )
            raise ValueError(f"Manifest layer {layer_id!r} is missing from PSD")
        image, texture_path = self._stored_plane_image(
            name, layer_id, layer_data, texture_dir
        )
        base_visible = (
            layer_data[1].is_visible
            if isinstance(layer_data[1], RootLayerRecord)
            else True
        )
        return SceneLayer(
            layer_id=layer_id,
            name=name,
            kind=scene_layer_kind(manifest_layer, z_index),
            texture_path=str(texture_path),
            image_data=image,
            transform=SceneTransform(
                position=scene_position_for_bounds(
                    layer_data[0], z_index, canvas_size, scene_origin
                )
            ),
            blend_mode=str(manifest_layer.get("blend_mode") or "normal"),
            mask_texture_path=_resolve_mask_texture_path(manifest_layer, texture_dir),
            visible=base_visible,
        )

    def _stored_plane_image(
        self,
        name: str,
        layer_id: str,
        layer_data: tuple[tuple[int, int, int, int], object],
        texture_dir: Path,
    ) -> tuple[Image.Image, Path]:
        """Validate a raw layer entry and persist its RGBA base texture."""
        raw_image = _unwrap_layer_record(layer_data[1])
        image = self._validated_raw_image(name, raw_image)
        if not isinstance(raw_image, Image.Image):
            raise TypeError(f"Layer {name!r} is not a Pillow image")
        image = raw_image.convert("RGBA")
        texture_path = texture_dir / f"{layer_id}.png"
        # The PNG is the durable owner of this layer's pixels: the texture
        # store is an LRU cache that evicts under memory pressure, and the
        # renderer's path fallback re-reads this file when evicted.
        image.save(texture_path)
        store_texture(str(texture_path), image)
        return image, texture_path

    def _map_frame_with_reveals(
        self, request: DesignMockupFrameRequest
    ) -> Sequence[SceneLayer]:
        """Map base planes for one frame and refresh animated reveal textures."""
        # Resolve each layer's selected keyframe ONCE per frame and share it
        # between the movement path (_base_plane_layer) and the reveal path
        # (_revealed_plane_layer); both used to sample the same sequence
        # independently, doubling validation and selection work per layer.
        keyframes = self._frame_keyframes(request)
        mapped = list(self._map_frame(request, keyframes))
        manifest_by_id = {
            str(item.get("id", "")): item for item in request.manifest_layers
        }
        silhouette = self._scene_silhouette(request)
        for index, layer in enumerate(mapped):
            if not layer.visible:
                # A plane outside its visibility window keeps its base
                # descriptor: no reveal texture is rendered, registered or
                # copied for pixels nothing will draw this frame. The frame
                # where it becomes visible still runs the reveal below, so
                # the first visible frame is unchanged.
                continue
            updated = self._revealed_plane_layer(
                request,
                layer,
                manifest_by_id[layer.layer_id],
                silhouette,
                keyframes.get(layer.layer_id),
            )
            if updated is not None:
                mapped[index] = updated
        return tuple(mapped)

    def _frame_keyframes(
        self, request: DesignMockupFrameRequest
    ) -> dict[str, Mapping[str, object] | None]:
        """Sample every base layer's keyframe for this frame, once each.

        Sampling at ``frame - 1`` instead of ``frame`` hands each layer the
        keyframe that preceded it, so the frame a layer first becomes visible
        adopts its lead-in pose (rest for a brush, off-screen source for a
        drag) instead of its first on-screen keyframe. The camera already
        frames the source pose during the intro via ``manifest_motion_keyframe``
        (which clamps to the first keyframe); sampling the layer a frame early
        keeps the artwork and the camera on the same pose, replacing the
        1-frame shot-start teleport with a 1-frame glide-in. The animator
        emits that lead-in keyframe at ``visible_range.start - 1`` for both
        brush and drag layers.
        """
        indexes = self._motion_indexes_for(request)
        sample_index = request.frame_index - 1
        return {
            layer.layer_id: keyframe_from_index(
                indexes.get(layer.layer_id, EMPTY_KEYFRAME_INDEX),
                sample_index,
            )
            for layer in request.base_layers
        }

    def _motion_indexes_for(
        self, request: DesignMockupFrameRequest
    ) -> Mapping[str, MotionKeyframeIndex]:
        """Return this scene's validated keyframe indexes, built once per scene.

        Every frame of a run samples the same immutable animator manifest, so
        validating (and frame-numbering) each layer's sequence a second time
        per frame — twice counting the movement and reveal paths — was pure
        repeat work growing with keyframe count. A different ``animator_layers``
        object (a new scene, a fresh debug bundle) rebuilds from scratch;
        malformed keyframes raise here on the scene's first frame with the
        same ``TypeError`` the per-frame path raised.
        """
        source = request.animator_layers
        if source is not self._motion_index_source or self._motion_index_cache is None:
            self._motion_index_cache = {
                layer_id: validated_motion_keyframe_index(payload)
                for layer_id, payload in source.items()
                if isinstance(payload, Mapping)
            }
            self._motion_index_source = source
        return self._motion_index_cache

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
        silhouette_image = _unwrap_layer_record(silhouette_image)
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
        keyframe: Mapping[str, object] | None,
    ) -> SceneLayer | None:
        """Rebuild one plane with its frame texture, or None when data is missing.

        ``keyframe`` is the selection already resolved for this layer by
        ``_frame_keyframes``; reveal placement must not sample the sequence a
        second time. The frame texture is attached by reference
        (``peek_texture_shared``): consumers only read it, and the renderer
        copies at its mutation boundary.
        """
        animator_layer = request.animator_layers.get(layer.layer_id, {})
        layer_id = str(manifest.get("id", ""))
        layer_data = request.layer_images.get(layer_id)
        if layer_data is None or not isinstance(animator_layer, Mapping):
            return None
        raw_image = self._validated_raw_image(
            layer.name, _unwrap_layer_record(layer_data[1])
        )
        destination = plane_destination(
            layer_data[0],
            request.scene_origin,
            keyframe,
            manifest,
            request.mapping,
        )
        if animation_type_of(manifest) in ANIMATED_TEXTURE_TYPES:
            texture_path = self._render_layer_texture(
                request,
                raw_image,
                manifest,
                silhouette,
                destination,
            )
        else:
            texture_path = Path(layer.texture_path)
        inline = peek_texture_shared(str(texture_path))
        if inline is None:
            # The texture was evicted from the LRU cache; use the in-memory
            # raw image from PSD extraction to keep the layer self-contained.
            inline = raw_image.convert("RGBA")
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
            image_data=inline,
        )

    def _validated_raw_image(self, name: str, raw_image: object) -> Image.Image:
        """Ensure the extracted layer payload is a Pillow image."""
        if not isinstance(raw_image, Image.Image):
            raise TypeError(f"Layer {name!r} is not a Pillow image")
        return raw_image

    def _map_frame(
        self,
        request: DesignMockupFrameRequest,
        keyframes: Mapping[str, Mapping[str, object] | None],
    ) -> Sequence[SceneLayer]:
        """Apply visibility windows and motion deltas to the base planes."""
        manifest_by_id = {
            str(item.get("id", "")): item for item in request.manifest_layers
        }
        return tuple(
            self._base_plane_layer(layer, manifest_by_id, request, keyframes)
            for layer in request.base_layers
        )

    def _base_plane_layer(
        self,
        layer: SceneLayer,
        manifest_by_id: Mapping[str, Mapping[str, object]],
        request: DesignMockupFrameRequest,
        keyframes: Mapping[str, Mapping[str, object] | None],
    ) -> SceneLayer:
        """Rebuild one base plane with its frame visibility and motion state."""
        manifest = manifest_by_id.get(layer.layer_id)
        if manifest is None:
            raise ValueError(
                f"Design mockup plane {layer.layer_id!r} is missing from manifest"
            )
        start_frame, end_frame = manifest_visible_range(manifest)
        visible = is_visible_at(manifest, start_frame, end_frame, request.frame_index)
        animator_layer = request.animator_layers.get(layer.layer_id, {})
        if not isinstance(animator_layer, Mapping):
            raise TypeError(f"Animator layer {layer.layer_id!r} must be a mapping")
        keyframe = keyframes.get(layer.layer_id)
        position, opacity = keyframed_motion(layer, manifest, keyframe, request.mapping)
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
            image_data=layer.image_data,
        )

    def _brush_progress(
        self,
        manifest_layer: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
    ) -> float:
        """Return brush reveal progress, or full progress for non-brush layers."""
        if animation_type_of(manifest_layer) != "brush":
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
            animation_type_of(manifest_layer) in ANIMATED_TEXTURE_TYPES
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
        is_cache_hit = rendered is not None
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
        # Skip the PNG encode+write on a reveal-cache hit: the file was already
        # saved when this cache_key was first computed, and the in-memory store
        # below keeps the image alive for the surface manager.  Re-writing
        # ~147 MB of PNG bytes every frame for a motion-blur sub-sample that
        # resolves to the same cache key is pure I/O waste.
        if not is_cache_hit:
            rendered.save(texture_path)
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
        if animation_type_of(manifest_layer) != "brush":
            return image
        return apply_brush_reveal(
            image,
            progress,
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
            animation_type_of(manifest_layer) not in ANIMATED_TEXTURE_TYPES
            or silhouette_layer is None
        ):
            return image
        return clip_brush_to_silhouette(
            image,
            destination,
            silhouette_layer,
            clipped,
            str(manifest_layer.get("source_direction", "top")),
            self._silhouette_cache,
        )


def _unwrap_layer_record(payload: object) -> object:
    """Return the Pillow image behind one extracted layer payload.

    Extraction wraps each layer in a :class:`RootLayerRecord` that carries the
    stable id and visibility flag; every other payload (a bare image from a
    test or the cache) is handed through untouched.
    """
    if isinstance(payload, RootLayerRecord):
        return payload.image
    return payload


def _resolve_mask_texture_path(
    manifest_layer: Mapping[str, object], texture_dir: Path
) -> str | None:
    """Resolve a manifest-relative mask marker against the scene texture dir."""
    marker = manifest_layer.get("mask_texture_path")
    if not marker:
        return None
    return str(texture_dir / str(marker))


__all__ = ["CapabilitiesDesignMockup"]
