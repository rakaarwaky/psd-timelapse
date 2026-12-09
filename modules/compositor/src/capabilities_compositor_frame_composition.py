"""Frame-composition capability: one ordered plane stack per scene frame."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path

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
from modules.shared.src.taxonomy_compositor_constant import (
    DEFAULT_FOCAL_LENGTH,
    UI_OVERSCAN_MARGIN,
)
from modules.shared.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.taxonomy_compositor_vo import (
    CameraTimeline,
    CompositedSceneVO,
    InteractionFrameContext,
)

from modules.shared.src.taxonomy_compositor_vo import (
    CameraTimeline,
    CompositedSceneVO,
    InteractionFrameContext,
)
from modules.shared.src.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)
from modules.shared.src.utility_texture_registry import (
    peek_texture_shared,
    with_inline_pixels,
)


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
        # Step 4: Render and wrap the UI shell and interaction overlay planes.
        ui_layer, interaction_layer = self._build_frame_overlays(
            scene, frame_index, camera_state, frame_layers
        )
        # Step 5: Assemble the ordered plane stack into the immutable descriptor.
        return SceneFrame(
            layers=(
                background_plane,
                canvas_plane,
                *with_inline_pixels(frame_layers),
                ui_layer,
                interaction_layer,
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
    ) -> tuple[SceneLayer, SceneLayer]:
        """Render and wrap the Photoshop UI shell and interaction overlays."""
        # Step 1: Generate the Photoshop UI shell texture for this frame.
        ui_shell = self._photoshop_ui.generate_photoshop_ui(
            scene.manifest_layers,
            scene.layer_images,
            frame_index,
            scene.output_size,
            scene.doc_canvas_rect,
            scene.total_frames,
        )
        # Step 2: Generate the cursor/brush interaction overlay texture.
        interaction_path = self._build_interaction_overlay(
            scene, frame_index, camera_state, frame_layers
        )
        # Step 3: Wrap both overlay textures into ordered scene planes.
        return (
            self._make_ui_layer(scene, ui_shell, frame_index, camera_state),
            self._make_interaction_layer(scene, interaction_path, camera_state),
        )

    def _build_interaction_overlay(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
        camera_state: CameraState,
        frame_layers: Sequence[SceneLayer],
    ) -> Path:
        """Generate the cursor/brush overlay texture for one frame.

        The live camera and this frame's design planes ride along so the
        overlay projects its anchors through the SAME camera as the artwork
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

    def _make_ui_layer(
        self,
        scene: CompositedSceneVO,
        ui_shell: object,
        frame_index: int,
        camera_state: CameraState,
    ) -> SceneLayer:
        """Build a world-attached Photoshop shell projected by the scene camera."""
        # Size and place the shell once against the canonical camera. The live
        # frame camera then pans and zooms this plane with the canvas/artwork.
        # Do not compensate from camera_state here: doing so creates a second,
        # artificial motion system and makes the chrome appear to float.
        del camera_state
        scale = (
            scene.mapping.output_plane_world_scale(plane_z=31.0) * UI_OVERSCAN_MARGIN
        )
        return SceneLayer(
            layer_id="photoshop-ui",
            name="Photoshop UI",
            kind=SceneLayerKind.UI,
            texture_path=str(scene.scene_tex_dir / f"ui-{frame_index:06d}.png"),
            image_data=ui_shell,
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, 31.0),
                scale=Scale3(scale, scale, 1.0),
            ),
            visible=True,
        )

    def _make_interaction_layer(
        self,
        scene: CompositedSceneVO,
        interaction_path: Path,
        camera_state: CameraState,
    ) -> SceneLayer:
        """Build the cursor and brush interaction overlay plane."""
        scale = scene.mapping.output_plane_world_scale(camera_state, plane_z=100.0)
        return SceneLayer(
            layer_id="interaction-overlay",
            name="Cursor and Brush UI",
            kind=SceneLayerKind.CURSOR,
            texture_path=str(interaction_path),
            image_data=peek_texture_shared(str(interaction_path)),
            transform=SceneTransform(
                position=Vector3(
                    camera_state.position.x,
                    camera_state.position.y,
                    100.0,
                ),
                scale=Scale3(scale, scale, 1.0),
            ),
            visible=True,
        )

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
