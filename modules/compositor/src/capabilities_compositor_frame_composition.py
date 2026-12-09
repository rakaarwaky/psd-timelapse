"""Frame-composition capability: one ordered plane stack per scene frame."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

from modules.compositor.src.contract_camera_projection_protocol import (
    ICameraProjectionProtocol,
)
from modules.compositor.src.contract_compositor_frame_composition_protocol import (
    ICompositorFrameCompositionProtocol,
)
from modules.compositor.src.contract_design_mockup_protocol import (
    IDesignMockupProtocol,
)
from modules.compositor.src.contract_interaction_ui_protocol import (
    IInteractionUIProtocol,
)
from modules.compositor.src.contract_photoshop_ui_protocol import (
    IPhotoshopUIProtocol,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_FOCAL_LENGTH,
    UI_OVERSCAN_MARGIN,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraTimeline,
    CompositedSceneVO,
    InteractionFrameContext,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)
from modules.compositor.src.utility_texture_registry import (
    with_inline_pixels,
)
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO


class CapabilitiesCompositorFrameComposition(ICompositorFrameCompositionProtocol):
    """Resolve a frame's planes and assemble the immutable SceneFrame."""

    # ─── Block 1: Module Declaration ───
    def __init__(
        self,
        interaction_ui: IInteractionUIProtocol,
        photoshop_ui: IPhotoshopUIProtocol,
        design_mockup: IDesignMockupProtocol,
        camera_projection: ICameraProjectionProtocol,
    ) -> None:
        self._interaction_ui = interaction_ui
        self._photoshop_ui = photoshop_ui
        self._design_mockup = design_mockup
        self._camera_projection = camera_projection
        # Scene-scoped camera timeline (built once, sampled per frame). The
        # source is the scene's manifest list itself — identity gates the
        # rebuild, so every frame of one immutable scene shares one validated
        # parse of the animated ranges and final action.
        self._timeline_source: Sequence[Mapping[str, object]] | None = None
        self._timeline: CameraTimeline | None = None

    # ─── Block 2: Module Contract ───
    def build_scene_frame(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
    ) -> SceneFrame:
        """Compose the ordered plane stack for one scene frame descriptor."""
        # Step 1: Resolve the per-frame camera and design mockup planes.
        camera_state, frame_layers = self._resolve_camera_and_design_planes(
            scene, frame_index
        )
        # Step 2: Rescale the static background plane for the animated framing.
        background_plane = self._scaled_background_plane(scene, camera_state)
        # Step 3: Rescale and position the document canvas plane locked to camera.
        canvas_plane = self._scaled_camera_locked_plane(
            scene.canvas_plane, scene, camera_state, plane_z=-100.0
        )
        # Step 4: Render and wrap the UI shell, rows strip, and interaction
        # overlay planes.
        ui_layers, interaction_layers = self._build_frame_overlays(
            scene, frame_index, camera_state, frame_layers
        )
        # Step 5: Assemble the ordered plane stack into the immutable descriptor.
        return SceneFrame(
            layers=(
                background_plane,
                canvas_plane,
                *with_inline_pixels(frame_layers),
                *ui_layers,
                *interaction_layers,
            ),
            camera=camera_state,
            output_size=scene.output_size,
            frame_index=frame_index,
        )

    # ─── Block 3: Module Helpers ───
    def _resolve_camera_and_design_planes(
        self, scene: CompositedSceneVO, frame_index: int
    ) -> tuple[CameraState, Sequence[SceneLayer]]:
        """Resolve the frame camera state and its design mockup planes."""
        # Canonical reference camera: neutral distance equal to the run's
        # camera_distance (== DEFAULT_CAMERA_DISTANCE for the current single-
        # config pipeline).  The per-frame animated camera is computed
        # separately via compute_frame_camera_state below; building the
        # reference here (not in utility_design_mockup_geometry) keeps one
        # source of truth when a future config overrides camera_distance.
        ref_cam = CameraState(
            position=Vector3(0.0, 0.0, scene.camera_distance),
            target=Vector3(0.0, 0.0, 0.0),
            focal_length=DEFAULT_FOCAL_LENGTH,
        )
        design_scale = scene.mapping.safe_zone_world_scale(
            scene.screen_transform.pixels_per_scene,
            ref_cam,
        )
        # Step 1: Compute the animated camera state for this frame, feeding it
        # the scene's camera timeline so the animated ranges and final action
        # are parsed once per scene instead of once per frame.
        camera_state = self._camera_projection.compute_frame_camera_state(
            scene.manifest_layers,
            scene.layer_images,
            scene.animator_layers,
            frame_index,
            scene.canvas_size,
            scene.scene_origin,
            design_scale,
            scene.camera_distance,
            timeline=self._camera_timeline(scene),
        )
        # Step 2: Map the design mockup planes against the resolved camera.
        frame_layers = self._design_mockup.generate_design_mockup(
            DesignMockupFrameRequest(
                base_layers=scene.design_mockup_layers,
                layer_images=scene.layer_images,
                manifest_layers=scene.manifest_layers,
                animator_layers=scene.animator_layers,
                frame_index=frame_index,
                canvas_size=scene.canvas_size,
                texture_dir=scene.scene_tex_dir,
                scene_origin=scene.scene_origin,
                screen_transform=scene.screen_transform,
                camera_state=camera_state,
                output_size=scene.output_size,
                mapping=scene.mapping,
            )
        )
        return camera_state, frame_layers

    def _camera_timeline(self, scene: CompositedSceneVO) -> CameraTimeline:
        """Build the scene's camera timeline once and reuse it every frame.

        Layer animation types and visible ranges are immutable for the life of
        the scene, so re-listing them per frame (and again during intro
        recursion) was O(frames x layers) allocations of scene-static data.
        """
        source = scene.manifest_layers
        if source is not self._timeline_source or self._timeline is None:
            self._timeline = CameraTimeline.from_manifest_layers(source)
            self._timeline_source = source
        return self._timeline

    def _scaled_background_plane(
        self, scene: CompositedSceneVO, camera_state: CameraState
    ) -> SceneLayer:
        """Rescale the static background plane to cover the projected frame."""
        # Step 1: Compute the full-frame background scale at its fixed depth.
        background_scale = self._camera_projection.plane_scale_for_full_frame(
            scene.output_size,
            camera_state,
            plane_z=-200.0,
        )
        # Step 2: Return the background plane re-scaled uniformly on X/Y.
        return replace(
            scene.background_plane,
            transform=self._scaled_plane_transform(
                scene.background_plane.transform, background_scale
            ),
        )

    def _scaled_camera_locked_plane(
        self,
        plane: SceneLayer,
        scene: CompositedSceneVO,
        camera_state: CameraState,
        plane_z: float,
    ) -> SceneLayer:
        """Keep the document plane in world space so the scene camera moves it."""
        # The plane is assembled against the canonical camera once. Recomputing
        # its position/scale from every animated camera pose cancels projection
        # and makes it slide independently from the artwork and Photoshop shell.
        del camera_state
        scale = scene.mapping.output_plane_world_scale(plane_z=plane_z)
        return replace(
            plane,
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, plane_z),
                rotation=plane.transform.rotation,
                scale=Scale3(scale, scale, plane.transform.scale.z),
            ),
        )

    def _build_frame_overlays(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
        camera_state: CameraState,
        frame_layers: Sequence[SceneLayer],
    ) -> tuple[list[SceneLayer], list[SceneLayer]]:
        """Render and wrap the Photoshop UI shell, rows strip, and interaction overlays.

        Returns ``(ui_layers, interaction_layers)`` where ``ui_layers`` is a
        list of one or two ``SceneLayer`` objects (the shell base and, when
        the rows band is non-trivial, the rows strip) and ``interaction_layers``
        is a list of up to two small sprite ``SceneLayer`` objects (cursor +
        brush ring) positioned at their projected output-frame coordinates.
        """
        # Step 1: Generate the Photoshop UI shell and rows textures.
        shell_image, rows_image = self._photoshop_ui.generate_photoshop_ui(
            scene.manifest_layers,
            scene.layer_images,
            frame_index,
            scene.output_size,
            scene.doc_canvas_rect,
            scene.total_frames,
        )
        # Step 2: Resolve the cursor/brush interaction sprites.
        interaction_sprites = self._build_interaction_sprites(
            scene, frame_index, camera_state, frame_layers
        )
        # Step 3: Wrap the shell and rows into ordered scene planes.
        ui_layers = self._make_ui_layers(scene, shell_image, rows_image, frame_index, camera_state)
        interaction_layers = self._make_interaction_layers(scene, interaction_sprites, camera_state)
        return ui_layers, interaction_layers

    def _build_interaction_sprites(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
        camera_state: CameraState,
        frame_layers: Sequence[SceneLayer],
    ) -> InteractionSpriteVO:
        """Resolve the cursor/brush interaction sprites for one frame.

        The live camera and this frame's design planes ride along so the
        sprites project their anchors through the SAME camera as the artwork
        (t_9f672973: the static screen mapping desynced cursor from pan).
        """
        interaction_context = InteractionFrameContext(
            output_size=scene.output_size,
            layer_images=scene.layer_images,
            manifest_layers=scene.manifest_layers,
            animator_layers=scene.animator_layers,
            texture_dir=scene.scene_tex_dir,
            scene_size=scene.canvas_size,
            scene_origin=scene.scene_origin,
            document_rect=scene.runtime_document_rect,
            screen_transform=scene.screen_transform,
            canvas_mapping=scene.mapping,
            camera_state=camera_state,
            frame_planes={layer.layer_id: layer for layer in frame_layers},
        )
        return self._interaction_ui.generate_interaction_ui(
            interaction_context, frame_index
        )

    def _make_ui_layers(
        self,
        scene: CompositedSceneVO,
        shell_image: object,
        rows_image: object,
        frame_index: int,
        camera_state: CameraState,
    ) -> list[SceneLayer]:
        """Build the world-attached Photoshop shell plane.

        The shell layer carries both the static chrome texture (``shell_image``)
        and the per-frame rows band (``rows_image``) via ``ui_composite``.
        The GPU rasterizer composites them in a single FBO pass (blit the
        shell texture into the FBO, then draw the rows strip as a small quad
        at the ``rows_offset`` position), eliminating the per-frame CPU
        ``shell.copy()`` + ``alpha_composite(rows)`` step.  The CPU software
        rasterizer falls back to the same compositing on the CPU.

        Both the shell and the rows band ride the same camera-projected plane
        at ``z=31``, so they move together with the canvas and artwork.
        """
        del camera_state
        if shell_image is None:
            return []
        scale = (
            scene.mapping.output_plane_world_scale(plane_z=31.0) * UI_OVERSCAN_MARGIN
        )
        rows_offset_y = self._photoshop_ui_rows_offset_y(scene.output_size)

        shell_layer = SceneLayer(
            layer_id="photoshop-ui",
            name="Photoshop UI",
            kind=SceneLayerKind.UI,
            texture_path=str(scene.scene_tex_dir / f"ui-{frame_index:06d}.png"),
            image_data=shell_image,
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, 31.0),
                scale=Scale3(scale, scale, 1.0),
            ),
            visible=True,
            ui_composite=(rows_image, (0, rows_offset_y)) if rows_image is not None else None,
        )
        return [shell_layer]

    @staticmethod
    def _photoshop_ui_rows_offset_y(output_size: tuple[int, int]) -> int:
        """Return the top edge of the Layers rows band in shell-local pixels.

        The rows strip is composited at this Y offset in the shell texture's
        local space.  The value is the same ``rows_region[1]`` the CPU
        ``alpha_composite`` path uses, resolved from the shell layout.
        """
        from modules.compositor.src.utility_photoshop_geometry import shell_layout

        return shell_layout(output_size).rows_region[1]

    def _make_interaction_layers(
        self,
        scene: CompositedSceneVO,
        sprites: InteractionSpriteVO,
        camera_state: CameraState,
    ) -> list[SceneLayer]:
        """Build small sprite layers for the cursor and brush ring.

        Each sprite is a small textured quad positioned at its projected
        output-frame coordinate, replacing the full-canvas transparent
        overlay that was allocated, PNG-encoded, and uploaded per frame.
        The GPU rasterizer draws them as small quads; the CPU software
        rasterizer composites them onto the canvas in memory.

        The world position is derived from the screen-space position: at
        ``z=100`` with the ``output_plane_world_scale`` the plane maps one
        world unit to ``scale`` screen pixels at the frame center, so a
        screen offset of ``(sx, sy)`` from the origin is
        ``(sx / scale, sy / scale)`` in world units.
        """
        layers: list[SceneLayer] = []
        scale = scene.mapping.output_plane_world_scale(camera_state, plane_z=100.0)
        if sprites.cursor_image is not None:
            cursor_x, cursor_y = sprites.cursor_position
            layers.append(
                SceneLayer(
                    layer_id="interaction-cursor",
                    name="Cursor Sprite",
                    kind=SceneLayerKind.CURSOR,
                    texture_path="",
                    image_data=sprites.cursor_image,
                    transform=SceneTransform(
                        position=Vector3(
                            cursor_x / scale,
                            cursor_y / scale,
                            100.0,
                        ),
                        scale=Scale3(scale, scale, 1.0),
                    ),
                    visible=True,
                )
            )
        if sprites.brush_image is not None:
            brush_x, brush_y = sprites.brush_position
            layers.append(
                SceneLayer(
                    layer_id="interaction-brush",
                    name="Brush Ring Sprite",
                    kind=SceneLayerKind.CURSOR,
                    texture_path="",
                    image_data=sprites.brush_image,
                    transform=SceneTransform(
                        position=Vector3(
                            brush_x / scale,
                            brush_y / scale,
                            100.0,
                        ),
                        scale=Scale3(scale, scale, 1.0),
                    ),
                    visible=True,
                )
            )
        return layers

    @staticmethod
    def _scaled_plane_transform(
        transform: SceneTransform, scale: float
    ) -> SceneTransform:
        """Return the plane transform re-scaled uniformly on X/Y."""
        return SceneTransform(
            position=transform.position,
            rotation=transform.rotation,
            scale=Scale3(scale, scale, transform.scale.z),
        )


__all__ = ["CapabilitiesCompositorFrameComposition"]
