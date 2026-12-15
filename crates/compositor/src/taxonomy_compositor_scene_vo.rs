//! 3D scene and camera value objects for the compositor domain.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_scene_vo.py`.
//! `SceneLayer::image_data` holds the raster pixels inline (the Python
//! `object` slot) — here the typed `image::RgbaImage`; the `texture_path`
//! branch stays the canonical external reference for the GPU path.

use std::sync::Arc;

use serde::{Deserialize, Serialize};

use crate::taxonomy_compositor_constant::{DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH};

/// Position or direction in scene coordinates.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Vector3 {
    /// X coordinate.
    pub x: f32,
    /// Y coordinate.
    pub y: f32,
    /// Z coordinate.
    pub z: f32,
}

impl Vector3 {
    /// Construct a `Vector3`.
    #[must_use]
    pub const fn new(x: f32, y: f32, z: f32) -> Self {
        Self { x, y, z }
    }

    /// Return the vector sum with `other`.
    #[must_use]
    pub fn add(&self, other: &Self) -> Self {
        Self {
            x: self.x + other.x,
            y: self.y + other.y,
            z: self.z + other.z,
        }
    }

    /// Return the difference with `other`.
    #[must_use]
    pub fn sub(&self, other: &Self) -> Self {
        Self {
            x: self.x - other.x,
            y: self.y - other.y,
            z: self.z - other.z,
        }
    }

    /// Scale by a scalar.
    #[must_use]
    pub fn scale(&self, scalar: f32) -> Self {
        Self {
            x: self.x * scalar,
            y: self.y * scalar,
            z: self.z * scalar,
        }
    }

    /// Return the Euclidean length.
    #[must_use]
    pub fn length(&self) -> f32 {
        (self.x * self.x + self.y * self.y + self.z * self.z).sqrt()
    }

    /// Return a unit vector in the same direction, or zero vector on a near-zero vector.
    #[must_use]
    pub fn normalize(&self) -> Self {
        let length = self.length();
        if length <= 1e-9 {
            return Self::default();
        }
        self.scale(1.0 / length)
    }

    /// Cross product with `other`.
    #[must_use]
    pub fn cross(&self, other: &Self) -> Self {
        Self {
            x: self.y * other.z - self.z * other.y,
            y: self.z * other.x - self.x * other.z,
            z: self.x * other.y - self.y * other.x,
        }
    }
}

/// Default plane center for full-frame camera projection (origin in scene space).
pub const DEFAULT_PLANE_CENTER: Vector3 = Vector3 {
    x: 0.0,
    y: 0.0,
    z: 0.0,
};

/// Independent scale for a scene object.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Scale3 {
    /// X scale.
    pub x: f32,
    /// Y scale.
    pub y: f32,
    /// Z scale.
    pub z: f32,
}

impl Default for Scale3 {
    fn default() -> Self {
        Self {
            x: 1.0,
            y: 1.0,
            z: 1.0,
        }
    }
}

impl Scale3 {
    /// Construct a `Scale3`.
    #[must_use]
    pub const fn new(x: f32, y: f32, z: f32) -> Self {
        Self { x, y, z }
    }

    /// Convert to a `Vector3` for matrix construction.
    #[must_use]
    pub const fn to_vector3(&self) -> Vector3 {
        Vector3 {
            x: self.x,
            y: self.y,
            z: self.z,
        }
    }
}

/// Euler rotation in degrees.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Rotation3 {
    /// X rotation in degrees.
    pub x: f32,
    /// Y rotation in degrees.
    pub y: f32,
    /// Z rotation in degrees.
    pub z: f32,
}

impl Rotation3 {
    /// Construct a `Rotation3`.
    #[must_use]
    pub const fn new(x: f32, y: f32, z: f32) -> Self {
        Self { x, y, z }
    }

    /// Convert to a `Vector3` for matrix construction.
    #[must_use]
    pub const fn to_vector3(&self) -> Vector3 {
        Vector3 {
            x: self.x,
            y: self.y,
            z: self.z,
        }
    }
}

/// World transform applied to a scene layer before camera projection.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct SceneTransform {
    /// World position.
    pub position: Vector3,
    /// Euler rotation in degrees.
    pub rotation: Rotation3,
    /// Local scale.
    pub scale: Scale3,
}

impl SceneTransform {
    /// Identity transform (origin, no rotation, unit scale).
    #[must_use]
    pub const fn identity() -> Self {
        Self {
            position: Vector3 {
                x: 0.0,
                y: 0.0,
                z: 0.0,
            },
            rotation: Rotation3 {
                x: 0.0,
                y: 0.0,
                z: 0.0,
            },
            scale: Scale3 {
                x: 1.0,
                y: 1.0,
                z: 1.0,
            },
        }
    }

    /// Construct with the given components.
    #[must_use]
    pub const fn new(position: Vector3, rotation: Rotation3, scale: Scale3) -> Self {
        Self {
            position,
            rotation,
            scale,
        }
    }
}

/// Semantic layer categories used by the scene builder.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SceneLayerKind {
    /// The document canvas plane.
    Canvas,
    /// The photographic mockup plane.
    Mockup,
    /// An extracted design layer plane.
    Design,
    /// An interaction-UI plane.
    Ui,
    /// A cursor plane.
    Cursor,
}

impl SceneLayerKind {
    /// Return the canonical lowercase identifier.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::Canvas => "canvas",
            Self::Mockup => "mockup",
            Self::Design => "design",
            Self::Ui => "ui",
            Self::Cursor => "cursor",
        }
    }
}

/// Independent textured plane in the compositing scene.
#[derive(Debug, Clone, PartialEq)]
pub struct SceneLayer {
    /// Stable layer identifier (Scripting manifest id).
    pub layer_id: String,
    /// Display name.
    pub name: String,
    /// Semantic layer category.
    pub kind: SceneLayerKind,
    /// Texture path on disk (the canonical external pixel reference).
    pub texture_path: String,
    /// World transform before camera projection.
    pub transform: SceneTransform,
    /// Layer opacity in `[0.0, 1.0]`.
    pub opacity: f32,
    /// Photoshop blend mode key (`"normal"` for standard alpha compositing).
    pub blend_mode: String,
    /// Optional mask texture path, composited into alpha at resolve time.
    pub mask_texture_path: Option<String>,
    /// Whether the layer participates in the frame.
    pub visible: bool,
    /// Inline decoded pixels (the Python `image_data` slot). `Some` wins over
    /// the texture path at resolve time.
    pub image_data: Option<image::RgbaImage>,
    /// Shared zero-copy reference to decoded pixels; checked before `image_data`.
    pub shared_image_data: Option<Arc<image::RgbaImage>>,
}

/// Structural view of the one surface-manager method the rasterizers use.
///
/// Mirrors the Python `SurfaceImageResolver` taxonomy protocol: rasterizers
/// accept any object that can resolve a layer to its RGBA pixels (the shared
/// pixel cache).
pub trait SurfaceImageResolver: Send + Sync {
    /// Resolve one scene layer to its RGBA pixels.
    fn resolve_layer_image(&self, layer: &SceneLayer) -> image::RgbaImage;
}

impl Default for SceneLayer {
    fn default() -> Self {
        Self {
            layer_id: String::new(),
            name: String::new(),
            kind: SceneLayerKind::Design,
            texture_path: String::new(),
            transform: SceneTransform::default(),
            opacity: 1.0,
            blend_mode: "normal".to_owned(),
            mask_texture_path: None,
            visible: true,
            image_data: None,
            shared_image_data: None,
        }
    }
}

impl SceneLayer {
    /// Return a borrowed reference to inline or shared pixel data, if present.
    #[must_use]
    pub fn pixels_ref(&self) -> Option<&image::RgbaImage> {
        self.shared_image_data
            .as_deref()
            .or(self.image_data.as_ref())
    }
    /// Construct a scene layer, validating the Python invariants.
    pub fn new(
        layer_id: impl Into<String>,
        name: impl Into<String>,
        kind: SceneLayerKind,
        texture_path: impl Into<String>,
    ) -> Result<Self, crate::taxonomy_compositor_error::SceneAssemblyError> {
        let layer_id = layer_id.into();
        let name = name.into();
        if layer_id.trim().is_empty() {
            return Err(crate::taxonomy_compositor_error::SceneAssemblyError::new(
                "Scene layer id must not be empty",
            ));
        }
        if name.trim().is_empty() {
            return Err(crate::taxonomy_compositor_error::SceneAssemblyError::new(
                "Scene layer name must not be empty",
            ));
        }
        Ok(Self {
            layer_id,
            name,
            kind,
            texture_path: texture_path.into(),
            transform: SceneTransform::identity(),
            opacity: 1.0,
            blend_mode: "normal".to_owned(),
            mask_texture_path: None,
            visible: true,
            image_data: None,
            shared_image_data: None,
        })
    }
}

/// Perspective camera state used for one rendered frame.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CameraState {
    /// Camera world position.
    pub position: Vector3,
    /// Look-at target.
    pub target: Vector3,
    /// World up direction.
    pub up: Vector3,
    /// Focal length in millimetres.
    pub focal_length: f32,
    /// Near clip plane distance.
    pub near_clip: f32,
    /// Far clip plane distance.
    pub far_clip: f32,
}

impl CameraState {
    /// Neutral front-facing camera centered on the origin (Python `canonical`).
    #[must_use]
    pub fn canonical() -> Self {
        Self {
            position: Vector3::new(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
            target: Vector3::default(),
            up: Vector3::new(0.0, 1.0, 0.0),
            focal_length: DEFAULT_FOCAL_LENGTH,
            near_clip: 10.0,
            far_clip: 10_000.0,
        }
    }

    /// Neutral front-facing camera at an explicit distance and focal length.
    #[must_use]
    pub fn canonical_with(distance: f32, focal_length: f32, far_clip: f32) -> Self {
        Self {
            position: Vector3::new(0.0, 0.0, distance),
            target: Vector3::default(),
            up: Vector3::new(0.0, 1.0, 0.0),
            focal_length,
            near_clip: 10.0,
            far_clip,
        }
    }

    /// Validate the Python `__post_init__` invariants.
    #[must_use]
    pub fn is_valid(&self) -> bool {
        self.focal_length > 0.0 && self.near_clip > 0.0 && self.far_clip > self.near_clip
    }
}

impl Default for CameraState {
    fn default() -> Self {
        Self::canonical()
    }
}

/// All independent layers needed to render a single frame.
#[derive(Debug, Clone, PartialEq)]
pub struct SceneFrame {
    /// Ordered plane stack (back-to-front).
    pub layers: Vec<SceneLayer>,
    /// Camera state for this frame.
    pub camera: CameraState,
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Zero-based frame index.
    pub frame_index: u32,
}

impl SceneFrame {
    /// Construct a frame, validating the Python invariants.
    pub fn new(
        layers: Vec<SceneLayer>,
        camera: CameraState,
        output_size: (u32, u32),
        frame_index: u32,
    ) -> Result<Self, crate::taxonomy_compositor_error::SceneAssemblyError> {
        if output_size.0 == 0 || output_size.1 == 0 {
            return Err(crate::taxonomy_compositor_error::SceneAssemblyError::new(
                "Scene frame output size must be positive",
            ));
        }
        Ok(Self {
            layers,
            camera,
            output_size,
            frame_index,
        })
    }
}

/// A 4×4 matrix used by the view/projection construction. Re-exported from the
/// warp taxonomy so scene consumers do not need a second crate path.
pub use crate::taxonomy_compositor_warp_vo::Mat4 as ViewMatrix;
