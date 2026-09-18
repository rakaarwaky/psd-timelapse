"""Frame-composition capability: one ordered plane stack per scene frame."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from modules.compositor.src.utility_texture_registry import (
    peek_texture,
    with_inline_pixels,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_compositor_frame_composition_protocol import (
    CompositorFrameCompositionProtocol,
)
from modules.shared.src.compositor.contract_design_mockup_protocol import (
    DesignMockupProtocol,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.shared.src.compositor.contract_photoshop_ui_protocol import (
    PhotoshopUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DEFAULT_FOCAL_LENGTH,
    UI_OVERSCAN_MARGIN,
    UI_PARALLAX_FACTOR,
    UI_ZOOM_FACTOR,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CompositedSceneVO,
    InteractionFrameContext,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.compositor.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)


class CapabilitiesCompositorFrameComposition(CompositorFrameCompositionProtocol):
    """Resolve a frame's planes and assemble the immutable SceneFrame."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(
        self,
        interaction_ui: InteractionUIProtocol,
        photoshop_ui: PhotoshopUIProtocol,
        design_mockup: DesignMockupProtocol,
        camera_projection: CameraProjectionProtocol,
    ) -> None:
        self._interaction_ui = interaction_ui
        self._photoshop_ui = photoshop_ui
        self._design_mockup = design_mockup
        self._camera_projection = camera_projection

    # ─── Block 2: Public Contract  ──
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

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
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
        # Step 1: Compute the animated camera state for this frame.
        camera_state = self._camera_projection.compute_frame_camera_state(
            scene.manifest_layers,
            scene.layer_images,
            scene.animator_layers,
            frame_index,
            scene.canvas_size,
            scene.scene_origin,
            design_scale,
            scene.camera_distance,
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
        """Rescale and position a screen-space plane locked to the perspective camera."""
        base_scale = scene.mapping.output_plane_world_scale(
            camera_state, plane_z=plane_z
        )
        cam_zoom_ratio = scene.camera_distance / max(1.0, camera_state.position.z)
        ui_zoom = 1.0 + (cam_zoom_ratio - 1.0) * UI_ZOOM_FACTOR
        scale = base_scale * ui_zoom
        pos_x = camera_state.position.x * (1.0 - UI_PARALLAX_FACTOR)
        pos_y = camera_state.position.y * (1.0 - UI_PARALLAX_FACTOR)
        return replace(
            plane,
            transform=SceneTransform(
                position=Vector3(pos_x, pos_y, plane_z),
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
        """Build the Photoshop UI shell plane with optional parallax and zoom factors."""
        base_scale = scene.mapping.output_plane_world_scale(camera_state, plane_z=31.0)
        cam_zoom_ratio = scene.camera_distance / max(1.0, camera_state.position.z)
        ui_zoom = 1.0 + (cam_zoom_ratio - 1.0) * UI_ZOOM_FACTOR
        scale = base_scale * UI_OVERSCAN_MARGIN * ui_zoom
        pos_x = camera_state.position.x * (1.0 - UI_PARALLAX_FACTOR)
        pos_y = camera_state.position.y * (1.0 - UI_PARALLAX_FACTOR)
        return SceneLayer(
            layer_id="photoshop-ui",
            name="Photoshop UI",
            kind=SceneLayerKind.UI,
            texture_path=str(scene.scene_tex_dir / f"ui-{frame_index:06d}.png"),
            image_data=ui_shell,
            transform=SceneTransform(
                position=Vector3(pos_x, pos_y, 31.0),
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
            image_data=peek_texture(str(interaction_path)),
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
