//! Video encoder path/dimension preparation and `ffmpeg-h264` fallback args.
//!
//! Mirrors `modules/renderer/src/utility_video_encoder.py`.
//! Imports `taxonomy_*` only (AES201 #5).

use std::path::{Path, PathBuf};

use crate::taxonomy_renderer_constant::{
    CRF_CAPABLE_CODECS, DEFAULT_ENCODE_TIMEOUT_SECONDS, DEFAULT_PIXEL_FORMAT, FALLBACK_CRF,
    FALLBACK_PRESET, FASTSTART_CODECS, MIN_ENCODE_TIMEOUT_SECONDS, VAAPI_DEVICE_PATH,
};
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{EncodingConfig, RecordingParams};

/// Resolve the encoding timeout from `PSD_TL_ENCODE_TIMEOUT` with a 30 s floor.
#[must_use]
pub fn encoding_timeout_seconds() -> u64 {
    std::env::var("PSD_TL_ENCODE_TIMEOUT")
        .ok()
        .and_then(|v| v.trim().parse::<i64>().ok())
        .map(|n| n.max(MIN_ENCODE_TIMEOUT_SECONDS as i64) as u64)
        .unwrap_or(DEFAULT_ENCODE_TIMEOUT_SECONDS)
}

/// Ensure width and height are even positive integers for H.264 4:2:0 alignment.
#[must_use]
pub const fn normalize_video_dimensions(size: (usize, usize)) -> (usize, usize) {
    let (w, h) = size;
    let w = if w == 0 {
        2
    } else if w.is_multiple_of(2) {
        w
    } else {
        w + 1
    };
    let h = if h == 0 {
        2
    } else if h.is_multiple_of(2) {
        h
    } else {
        h + 1
    };
    (w, h)
}

/// Resolve the effective encoding configuration for a recording session.
#[must_use]
pub fn resolve_encoding_config(
    codec: &str,
    config: Option<&EncodingConfig>,
    crf: Option<u8>,
    preset: Option<&str>,
) -> EncodingConfig {
    if let Some(cfg) = config {
        return cfg.clone();
    }
    EncodingConfig {
        codec: codec.to_owned(),
        crf: crf.unwrap_or(FALLBACK_CRF),
        preset: preset.unwrap_or(FALLBACK_PRESET).to_owned(),
        pixel_format: DEFAULT_PIXEL_FORMAT.to_owned(),
    }
}

/// Create parent directories and clear any stale non-symlink output file.
///
/// # Errors
///
/// Returns `RendererError::VideoEncoding` if `output_path` is a symlink or directory creation fails.
pub fn prepare_output_file(output_path: &Path) -> Result<PathBuf, RendererError> {
    let abs = if output_path.is_absolute() {
        output_path.to_path_buf()
    } else {
        std::env::current_dir()?.join(output_path)
    };
    if let Some(parent) = abs.parent()
        && !parent.as_os_str().is_empty()
    {
        std::fs::create_dir_all(parent)?;
    }
    if abs
        .symlink_metadata()
        .map(|m| m.file_type().is_symlink())
        .unwrap_or(false)
    {
        return Err(RendererError::VideoEncoding(format!(
            "Refusing to remove symlink at '{}'; output path must not be a symlink",
            abs.display()
        )));
    }
    if abs.exists() {
        let _ = std::fs::remove_file(&abs);
    }
    Ok(abs)
}

/// Create the PNG sequence directory and clear stale `frame_*.png` files.
///
/// # Errors
///
/// Returns `RendererError::VideoEncoding` if `output_dir` is a symlink or I/O fails.
pub fn prepare_output_sequence(output_dir: &Path) -> Result<PathBuf, RendererError> {
    let abs = if output_dir.is_absolute() {
        output_dir.to_path_buf()
    } else {
        std::env::current_dir()?.join(output_dir)
    };
    if abs
        .symlink_metadata()
        .map(|m| m.file_type().is_symlink())
        .unwrap_or(false)
    {
        return Err(RendererError::VideoEncoding(format!(
            "Refusing to write into symlink at '{}'; output directory must not be a symlink",
            abs.display()
        )));
    }
    std::fs::create_dir_all(&abs)?;
    for entry in std::fs::read_dir(&abs)? {
        let entry = entry?;
        let path = entry.path();
        let name = path.file_name().and_then(|n| n.to_str()).unwrap_or("");
        if name.starts_with("frame_")
            && name.ends_with(".png")
            && path
                .symlink_metadata()
                .map(|m| m.is_file() && !m.file_type().is_symlink())
                .unwrap_or(false)
        {
            let _ = std::fs::remove_file(&path);
        }
    }
    Ok(abs)
}

/// Build FFmpeg command-line arguments for rawvideo RGBA stdin streaming (`ffmpeg-h264` fallback).
#[must_use]
pub fn build_ffmpeg_command_args(
    ffmpeg_path: &str,
    output_path: &Path,
    size: (usize, usize),
    request: &RecordingParams,
    config: &EncodingConfig,
) -> Vec<String> {
    let fps = (request.fps.round() as u32).max(1);
    let codec = config.codec.as_str();
    let png_sequence = request.png_sequence;
    let aspect_ratio = request.aspect_ratio.as_ref().map(|a| a.value.as_str());
    let (w, h) = normalize_video_dimensions(size);
    let is_vaapi = matches!(codec, "h264_vaapi" | "hevc_vaapi" | "av1_vaapi");
    let mut cmd = vec![
        ffmpeg_path.to_owned(),
        "-y".to_owned(),
        "-threads".to_owned(),
        "0".to_owned(),
        "-loglevel".to_owned(),
        "error".to_owned(),
    ];
    if is_vaapi {
        cmd.push("-vaapi_device".to_owned());
        cmd.push(VAAPI_DEVICE_PATH.to_owned());
    }
    cmd.extend([
        "-f".to_owned(),
        "rawvideo".to_owned(),
        "-vcodec".to_owned(),
        "rawvideo".to_owned(),
        "-s".to_owned(),
        format!("{w}x{h}"),
        "-pix_fmt".to_owned(),
        "rgba".to_owned(),
        "-r".to_owned(),
        fps.to_string(),
        "-i".to_owned(),
        "-".to_owned(),
    ]);

    if png_sequence {
        cmd.extend([
            "-c:v".to_owned(),
            "png".to_owned(),
            "-pix_fmt".to_owned(),
            "rgba".to_owned(),
        ]);
    } else if is_vaapi {
        cmd.extend([
            "-vf".to_owned(),
            "format=nv12,hwupload".to_owned(),
            "-c:v".to_owned(),
            codec.to_owned(),
            "-b:v".to_owned(),
            "8M".to_owned(),
            "-maxrate".to_owned(),
            "12M".to_owned(),
            "-bufsize".to_owned(),
            "16M".to_owned(),
        ]);
    } else {
        cmd.extend(["-c:v".to_owned(), codec.to_owned()]);
        if codec == "libopenh264" {
            cmd.extend(["-pix_fmt".to_owned(), DEFAULT_PIXEL_FORMAT.to_owned()]);
        } else {
            if CRF_CAPABLE_CODECS.contains(&codec) {
                cmd.extend([
                    "-preset".to_owned(),
                    config.preset.clone(),
                    "-crf".to_owned(),
                    config.crf.to_string(),
                ]);
            }
            cmd.extend(["-pix_fmt".to_owned(), config.pixel_format.clone()]);
        }
    }

    if !png_sequence && FASTSTART_CODECS.contains(&codec) {
        cmd.extend(["-movflags".to_owned(), "+faststart".to_owned()]);
    }
    if !png_sequence && let Some(aspect) = aspect_ratio {
        cmd.extend(["-aspect".to_owned(), aspect.to_owned()]);
    }
    if png_sequence {
        cmd.push(output_path.join("frame_%06d.png").display().to_string());
    } else {
        cmd.push(output_path.display().to_string());
    }
    cmd
}
