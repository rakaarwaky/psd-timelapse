//! Interaction UI capability to generate cursor and brush overlay planes.
//!
//! Mirrors `modules/compositor/src/capabilities_interaction_ui.py`. Both
//! sprites are placed in **output-pixel** coordinates: when the context
//! carries a live camera + per-frame planes, the anchor rotates through the
//! camera's perspective (magnification via the plane's own scale and depth);
//! otherwise it falls back to the static screen-transform + canvas-mapping
//! composition.

use image::{Rgba, RgbaImage};
use serde_json::Value;

use crate::contract_compositor_protocol::IInteractionUIProtocol;
use crate::taxonomy_compositor_cache_vo::as_float;
use crate::taxonomy_compositor_constant::{
    BRUSH_INK, BRUSH_INNER_INK, CURSOR_FOLLOW_THROUGH_FRAMES, CURSOR_FOLLOW_THROUGH_STRENGTH,
    SENSOR_HEIGHT_MM,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_scene_vo::SceneLayer;
use crate::taxonomy_compositor_vo::{
    InteractionFrameContext, InteractionSpriteVO, clean_layer_name,
};
use crate::utility_brush_reveal::manifest_brush_progress;
use crate::utility_camera_framing::{manifest_motion_keyframe, world_to_output_point};
use crate::utility_manifest_ui::{
    brush_cursor_position, brush_cursor_radius, load_mouse_cursor, manifest_brush_size,
};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Resolve cursor and brush sprites with their projected positions.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesInteractionUI;

struct LayerUiInput<'a> {
    layer_id: &'a str,
    animator_layer: &'a Value,
    bbox: (u32, u32, u32, u32),
    image: &'a RgbaImage,
    frame_index: usize,
    source_direction: &'a str,
    motion: &'a str,
    animation_type: &'a str,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl IInteractionUIProtocol for CapabilitiesInteractionUI {
    fn generate_interaction_ui(
        &self,
        context: &InteractionFrameContext,
        frame_index: usize,
    ) -> Result<InteractionSpriteVO, CompositorDomainError> {
        if context.canvas_mapping.is_none() {
            return Err(CompositorDomainError::Validation(
                "InteractionFrameContext.canvas_mapping is required".to_owned(),
            ));
        }
        for manifest in &context.manifest_layers {
            if let Some(sprite) = self.resolve_layer_sprites(context, manifest, frame_index) {
                return Ok(sprite);
            }
        }
        Ok(InteractionSpriteVO::empty())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesInteractionUI {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
    fn resolve_layer_sprites(
        &self,
        context: &InteractionFrameContext,
        manifest: &Value,
        frame_index: usize,
    ) -> Option<InteractionSpriteVO> {
        let layer_id = manifest
            .get("id")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_owned();
        let animator_layer = context
            .animator_layers
            .get(&layer_id)
            .cloned()
            .unwrap_or(Value::Object(Default::default()));
        if !animator_layer.is_object() {
            return None;
        }
        let animation_type = manifest
            .get("animation_type")
            .and_then(Value::as_str)
            .unwrap_or("none")
            .to_lowercase();
        let (bbox, image) = context.layer_images.get(&layer_id)?;
        let source_direction = manifest
            .get("source_direction")
            .and_then(Value::as_str)
            .unwrap_or("top")
            .to_owned();
        let motion = manifest
            .get("motion")
            .and_then(Value::as_str)
            .unwrap_or("vertical")
            .to_owned();
        let name = clean_layer_name(manifest.get("name").and_then(Value::as_str).unwrap_or(""));

        let input = LayerUiInput {
            layer_id: &layer_id,
            animator_layer: &animator_layer,
            bbox: *bbox,
            image,
            frame_index,
            source_direction: &source_direction,
            motion: &motion,
            animation_type: &animation_type,
        };
        let (final_cursor_position, final_brush_position) =
            self.anchor_positions(context, &input)?;
        let brush_size = manifest_brush_size(&animator_layer, frame_index);
        let brush_progress = manifest_brush_progress(&animator_layer, frame_index);
        let radius = brush_cursor_radius((image.width(), image.height()), brush_size);

        let (lagged_cursor, lagged_brush) =
            lag_positions(final_cursor_position, final_brush_position, frame_index);

        let cursor_image = if animation_type == "drag" {
            load_mouse_cursor(&context.texture_dir).ok()
        } else {
            None
        };
        let brush_image = if animation_type == "brush" && brush_progress > 0.0 {
            Some(render_brush_ring(radius))
        } else {
            None
        };
        let _ = name;

        Some(InteractionSpriteVO {
            cursor_image,
            cursor_position: lagged_cursor,
            brush_image,
            brush_position: lagged_brush,
            brush_radius: radius * (1.0 - brush_progress * 0.15),
        })
    }

    fn anchor_positions(
        &self,
        context: &InteractionFrameContext,
        input: &LayerUiInput<'_>,
    ) -> Option<((f32, f32), (f32, f32))> {
        let (screen, _camera, frame_plane) = match (
            &context.screen_transform,
            &context.camera_state,
            &context.frame_planes,
        ) {
            (Some(st), Some(cam), Some(planes)) => {
                (Some(st), Some(cam), planes.get(input.layer_id))
            }
            _ => (None, None, None),
        };
        let _ = screen;
        if let (Some(camera), Some(plane)) = (context.camera_state.as_ref(), frame_plane) {
            return Some(world_anchored_positions(context, camera, plane, input));
        }
        // Static fallback: native bounds through the screen transform.
        let transform = context.screen_transform?;
        let destination_native = (
            i32::from(input.bbox.0 as u16),
            i32::from(input.bbox.1 as u16),
        );
        let brush_progress = manifest_brush_progress(input.animator_layer, input.frame_index);
        let (bx, by) = brush_cursor_position(
            destination_native,
            (input.image.width(), input.image.height()),
            brush_progress,
            input.source_direction,
            input.motion,
        );
        let (ox, oy) = transform.native_to_output((bx, by));
        let motion_keyframe = manifest_motion_keyframe(input.animator_layer, input.frame_index);
        let (cursor_x, cursor_y) = match motion_keyframe {
            Some(kf) => {
                let kx = as_float(kf.get("x"), bx);
                let ky = as_float(kf.get("y"), by);
                transform.native_to_output((kx, ky))
            }
            None => (ox, oy),
        };
        Some(((cursor_x, cursor_y), (ox, oy)))
    }
}

fn lag_positions(
    cursor: (f32, f32),
    brush: (f32, f32),
    frame_index: usize,
) -> ((f32, f32), (f32, f32)) {
    let _ = frame_index;
    // Follow-through: spring the anchor a fraction toward the origin so the
    // final approach overshoots softly instead of snapping.
    let lag = 1.0 - CURSOR_FOLLOW_THROUGH_FRAMES as f32 * CURSOR_FOLLOW_THROUGH_STRENGTH;
    let lag = lag.clamp(0.0, 1.0);
    (
        (cursor.0 * lag, cursor.1 * lag),
        (brush.0 * lag, brush.1 * lag),
    )
}

fn world_anchored_positions(
    context: &InteractionFrameContext,
    camera: &crate::taxonomy_compositor_scene_vo::CameraState,
    plane: &SceneLayer,
    input: &LayerUiInput<'_>,
) -> ((f32, f32), (f32, f32)) {
    let bbox = &input.bbox;
    let image_size = (input.image.width(), input.image.height());
    let animator_layer = input.animator_layer;
    let frame_index = input.frame_index;
    let animation_type = input.animation_type;
    let source_direction = input.source_direction;
    let motion = input.motion;
    let depth = (camera.position.z - plane.transform.position.z).max(1e-3);
    let pinhole = camera.focal_length * context.output_size.1 as f32 / SENSOR_HEIGHT_MM;
    let pixels_per_plane_pixel = plane.transform.scale.x * pinhole / depth;

    let destination_native = (i32::from(bbox.0 as u16), i32::from(bbox.1 as u16));
    let brush_progress = manifest_brush_progress(animator_layer, frame_index);
    let (brush_native_x, brush_native_y) = brush_cursor_position(
        destination_native,
        image_size,
        brush_progress,
        source_direction,
        motion,
    );
    let motion_keyframe = manifest_motion_keyframe(animator_layer, frame_index);
    let modal_point = match motion_keyframe {
        Some(kf) => (
            as_float(kf.get("x"), brush_native_x),
            as_float(kf.get("y"), brush_native_y),
        ),
        None => (brush_native_x, brush_native_y),
    };
    let _ = animation_type;

    let brush_world = (
        plane.transform.position.x
            + (brush_native_x - (bbox.0 + bbox.2) as f32 / 2.0) * plane.transform.scale.x,
        plane.transform.position.y
            - (brush_native_y - (bbox.1 + bbox.3) as f32 / 2.0) * plane.transform.scale.y,
    );
    let cursor_world = (
        plane.transform.position.x
            + (modal_point.0 - (bbox.0 + bbox.2) as f32 / 2.0) * plane.transform.scale.x,
        plane.transform.position.y
            - (modal_point.1 - (bbox.1 + bbox.3) as f32 / 2.0) * plane.transform.scale.y,
    );
    let plane_z = plane.transform.position.z;
    let _ = pixels_per_plane_pixel;
    let brush_out = world_to_output_point(
        context.output_size,
        camera,
        (brush_world.0, brush_world.1, plane_z),
    );
    let cursor_out = world_to_output_point(
        context.output_size,
        camera,
        (cursor_world.0, cursor_world.1, plane_z),
    );
    (cursor_out, brush_out)
}

fn render_brush_ring(radius: f32) -> RgbaImage {
    let size = (radius * 2.0).ceil().max(8.0) as u32 + 4;
    let mut image = RgbaImage::new(size, size);
    let center = (size as f32 / 2.0, size as f32 / 2.0);
    let steps = ((radius * 8.0) as u32).max(32);
    for step in 0..steps {
        let angle = std::f32::consts::TAU * step as f32 / steps as f32;
        let x = (center.0 + radius * angle.cos()).round() as i64;
        let y = (center.1 + radius * angle.sin()).round() as i64;
        if x >= 0 && y >= 0 && (x as u32) < size && (y as u32) < size {
            image.put_pixel(x as u32, y as u32, Rgba(BRUSH_INK));
        }
        let ix = (center.0 + radius * 0.75 * angle.cos()).round() as i64;
        let iy = (center.1 + radius * 0.75 * angle.sin()).round() as i64;
        if ix >= 0 && iy >= 0 && (ix as u32) < size && (iy as u32) < size {
            image.put_pixel(ix as u32, iy as u32, Rgba(BRUSH_INNER_INK));
        }
    }
    image
}
