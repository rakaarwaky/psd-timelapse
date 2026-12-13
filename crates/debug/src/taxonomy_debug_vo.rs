//! Value objects for the visual-debug composition contract (ARCH S1).
//!
//! Mirrors `modules/debug/src/taxonomy_debug_vo.py`. The aggregate dispatch
//! types (`DebugOperationVO`, `DebugRequestVO`, `DebugResponseVO`) speak the
//! layer boundary in taxonomy VOs only.

use image::RgbaImage;
use psd_compositor::taxonomy_compositor_scene_vo::{CameraState, SceneLayer};
use psd_compositor::taxonomy_compositor_vo::CompositedSceneVO;
use psd_shared::taxonomy_common_constant::{DEFAULT_FPS, DEFAULT_OUTPUT_SIZE};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use serde::{Deserialize, Serialize};

use crate::taxonomy_debug_error::DebugDomainError;

/// Diagnostic renders are certified against the locked portrait output spec.
pub const DEBUG_OUTPUT_SIZE: (u32, u32) = DEFAULT_OUTPUT_SIZE;

/// Integer rectangle `(left, top, right, bottom)` for safe-area overlays.
pub type DebugRect = (i32, i32, i32, i32);

/// Combined scene `(size, origin)` inferred from extracted root layers.
pub type SceneBounds = ((u32, u32), (u32, u32));

/// Precomputed viewport regions drawn on safe-area debug overlays.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SafeAreaRegionsVO {
    /// Full output frame bounds `(0, 0, width, height)`.
    pub output: DebugRect,
    /// Inner Photoshop document viewport bounds.
    pub document_viewport: DebugRect,
    /// Safe area inset inside `document_viewport`.
    pub document_safe: DebugRect,
}

/// Compose one mockup debug frame: mapped layers shot with one camera.
#[derive(Debug, Clone, PartialEq)]
pub struct DebugFrameRequestVO {
    /// Camera state for the frame.
    pub camera: CameraState,
    /// Destination PNG path.
    pub output_path: FilePath,
    /// Scene layers to rasterize.
    pub layers: Vec<SceneLayer>,
    /// Zero-based frame index.
    pub frame_index: usize,
    /// Frame rate used for timestamp overlay.
    pub fps: f32,
    /// Output canvas dimensions `(width, height)`.
    pub output_size: (u32, u32),
}

impl DebugFrameRequestVO {
    /// Construct a `DebugFrameRequestVO` with locked defaults for fps and output size.
    #[must_use]
    pub fn new(camera: CameraState, output_path: FilePath) -> Self {
        Self {
            camera,
            output_path,
            layers: Vec::new(),
            frame_index: 0,
            fps: DEFAULT_FPS as f32,
            output_size: DEBUG_OUTPUT_SIZE,
        }
    }
}

/// One XDG debug subdirectory name (`ui-<stem>`, `mockup-<stem>`, ...).
///
/// Wrapped so the layer boundary speaks taxonomy VOs instead of bare `String` (AES402).
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct DebugSubdirVO {
    value: String,
}

impl DebugSubdirVO {
    /// Validate and construct a single-segment debug subdirectory token.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError::Validation`] if `value` is empty/whitespace,
    /// has leading/trailing whitespace or control characters, is `.` or `..`, or
    /// contains `/` or `\`.
    pub fn new(value: impl Into<String>) -> Result<Self, DebugDomainError> {
        let raw = value.into();
        if raw.trim().is_empty() {
            return Err(DebugDomainError::validation(
                "debug subdir name is required",
            ));
        }
        if raw != raw.trim() || raw.chars().any(char::is_control) {
            return Err(DebugDomainError::validation(
                "debug subdir name must not contain leading/trailing whitespace or control characters",
            ));
        }
        if raw == "." || raw == ".." || raw.contains('/') || raw.contains('\\') {
            return Err(DebugDomainError::validation(
                "debug subdir name must be a single path segment",
            ));
        }
        Ok(Self { value: raw })
    }

    /// Return the validated subdirectory string.
    #[must_use]
    pub fn as_str(&self) -> &str {
        &self.value
    }
}

/// Composite one cursor overlay onto the debug checkerboard backdrop.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DebugCursorFrameRequestVO {
    /// Destination PNG path.
    pub output_path: FilePath,
    /// Optional cursor overlay image path (checked in texture registry first).
    pub cursor_path: Option<FilePath>,
    /// Zero-based frame index.
    pub frame_index: usize,
    /// Output canvas dimensions `(width, height)`.
    pub output_size: (u32, u32),
}

impl DebugCursorFrameRequestVO {
    /// Construct a `DebugCursorFrameRequestVO` with default output size.
    #[must_use]
    pub fn new(output_path: FilePath) -> Self {
        Self {
            output_path,
            cursor_path: None,
            frame_index: 0,
            output_size: DEBUG_OUTPUT_SIZE,
        }
    }
}

/// Request verbs the Debug aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum DebugOperationVO {
    /// Resolve (and optionally sweep) an XDG debug output directory.
    ResolveDebugDir,
    /// Render mockup debug frame(s) and optional contact sheet from a PSD.
    RunMockup,
    /// Render mockup debug frame(s) from a pre-built `CompositedSceneVO`.
    RunMockupFromScene,
    /// Render isolated cursor/brush debug frame(s) from a PSD.
    RunCursor,
    /// Render isolated cursor/brush debug frame(s) from a pre-built `CompositedSceneVO`.
    RunCursorFromScene,
    /// Inspect 2.5D scene geometry and safe-zone mapping for a PSD.
    RunInspect,
}

/// One requested debug verb and its operands.
#[derive(Debug, Clone)]
pub struct DebugRequestVO {
    /// Operation verb to execute.
    pub operation: DebugOperationVO,
    /// Subdirectory token for `ResolveDebugDir`.
    pub subdir: Option<DebugSubdirVO>,
    /// Explicit directory override.
    pub explicit_dir: Option<FilePath>,
    /// Input PSD file path.
    pub file_path: Option<PsdFilePathVO>,
    /// Optional single frame index; `None` samples five spread frames.
    pub frame_index: Option<usize>,
    /// Optional explicit output directory.
    pub output_dir: Option<FilePath>,
    /// Whether `RunMockup` also writes `contact-sheet.png`.
    pub contact_sheet: bool,
    /// Cached scene VO for `RunMockupFromScene` / `RunCursorFromScene`.
    pub scene: Option<CompositedSceneVO>,
    /// Whether `RunInspect` formats output as JSON.
    pub as_json: bool,
}

impl Default for DebugRequestVO {
    fn default() -> Self {
        Self {
            operation: DebugOperationVO::ResolveDebugDir,
            subdir: None,
            explicit_dir: None,
            file_path: None,
            frame_index: Some(0),
            output_dir: None,
            contact_sheet: false,
            scene: None,
            as_json: false,
        }
    }
}

impl DebugRequestVO {
    /// Construct a `ResolveDebugDir` request.
    #[must_use]
    pub fn resolve_debug_dir(subdir: DebugSubdirVO, explicit_dir: Option<FilePath>) -> Self {
        Self {
            operation: DebugOperationVO::ResolveDebugDir,
            subdir: Some(subdir),
            explicit_dir,
            ..Self::default()
        }
    }

    /// Construct a `RunMockup` request.
    #[must_use]
    pub fn run_mockup(
        file_path: PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<FilePath>,
        contact_sheet: bool,
    ) -> Self {
        Self {
            operation: DebugOperationVO::RunMockup,
            file_path: Some(file_path),
            frame_index,
            output_dir,
            contact_sheet,
            ..Self::default()
        }
    }

    /// Construct a `RunMockupFromScene` request.
    #[must_use]
    pub fn run_mockup_from_scene(
        scene: CompositedSceneVO,
        frame_index: Option<usize>,
        output_dir: Option<FilePath>,
    ) -> Self {
        Self {
            operation: DebugOperationVO::RunMockupFromScene,
            scene: Some(scene),
            frame_index,
            output_dir,
            ..Self::default()
        }
    }

    /// Construct a `RunCursor` request.
    #[must_use]
    pub fn run_cursor(
        file_path: PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<FilePath>,
    ) -> Self {
        Self {
            operation: DebugOperationVO::RunCursor,
            file_path: Some(file_path),
            frame_index,
            output_dir,
            ..Self::default()
        }
    }

    /// Construct a `RunCursorFromScene` request.
    #[must_use]
    pub fn run_cursor_from_scene(
        scene: CompositedSceneVO,
        frame_index: Option<usize>,
        output_dir: Option<FilePath>,
    ) -> Self {
        Self {
            operation: DebugOperationVO::RunCursorFromScene,
            scene: Some(scene),
            frame_index,
            output_dir,
            ..Self::default()
        }
    }

    /// Construct a `RunInspect` request.
    #[must_use]
    pub fn run_inspect(file_path: PsdFilePathVO, as_json: bool) -> Self {
        Self {
            operation: DebugOperationVO::RunInspect,
            file_path: Some(file_path),
            as_json,
            ..Self::default()
        }
    }
}

/// 2D size payload for `DebugSceneReportVO`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct DebugSizeVO {
    /// Width in pixels.
    pub width: u32,
    /// Height in pixels.
    pub height: u32,
}

/// 2D point payload for `DebugSceneReportVO`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct DebugOriginVO {
    /// X coordinate in pixels.
    pub x: u32,
    /// Y coordinate in pixels.
    pub y: u32,
}

/// 2D rectangle payload `(x, y, width, height)` for `DebugSceneReportVO`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct DebugRectReportVO {
    /// Left X coordinate in pixels.
    pub x: i32,
    /// Top Y coordinate in pixels.
    pub y: i32,
    /// Width in pixels.
    pub width: i32,
    /// Height in pixels.
    pub height: i32,
}

/// Machine-readable scene geometry report returned by `RunInspect`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DebugSceneReportVO {
    /// Inspected PSD file path.
    pub file: String,
    /// Combined bounding size of visible root layers.
    pub scene_size: DebugSizeVO,
    /// Top-left origin of visible root layers.
    pub scene_origin: DebugOriginVO,
    /// Photoshop document viewport rectangle `(x, y, width, height)`.
    pub document_rect: DebugRectReportVO,
    /// Locked output frame dimensions.
    pub output_size: DebugSizeVO,
}

/// Envelope wrapping the concrete value each debug verb returns.
#[derive(Debug, Clone)]
pub struct DebugResponseVO {
    /// Operation that produced this response.
    pub operation: DebugOperationVO,
    /// Resolved debug directory (for `ResolveDebugDir`).
    pub debug_dir: Option<FilePath>,
    /// Exit code (`0` on success).
    pub exit_code: i32,
    /// Rendered mockup frames `(frame_index, image)` when applicable.
    pub rendered_frames: Option<Vec<(usize, RgbaImage)>>,
    /// Scene geometry report (for `RunInspect`).
    pub inspect_report: Option<DebugSceneReportVO>,
}

impl DebugResponseVO {
    /// Construct a minimal response for `operation` with exit code 0.
    #[must_use]
    pub fn ok(operation: DebugOperationVO) -> Self {
        Self {
            operation,
            debug_dir: None,
            exit_code: 0,
            rendered_frames: None,
            inspect_report: None,
        }
    }
}
