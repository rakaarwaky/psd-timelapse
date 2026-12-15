//! Video encoder capability using `craft-gpu-yuv`, `craft-video` (H.264), and `craft-media` (`Mp4Writer`).
//!
//! Replaces the Python `ffmpeg` subprocess pipe (§11), while preserving the
//! `ffmpeg-h264` fallback feature and argument builder in `utility_encode_args.rs`.

#[cfg(not(feature = "ffmpeg-h264"))]
use std::fs::File;
use std::path::PathBuf;
use std::sync::Mutex;

#[cfg(not(feature = "ffmpeg-h264"))]
use craft_gpu_yuv::cpu::convert as rgba_to_yuv_cpu;
#[cfg(not(feature = "ffmpeg-h264"))]
use craft_gpu_yuv::{Conversion, Format, Matrix, Range};
#[cfg(not(feature = "ffmpeg-h264"))]
use craft_media::isobmff::{
    AvcConfig, Brand, Mp4Writer, SampleEntry, TrackConfig, WriteSample, WriterOptions,
};
#[cfg(not(feature = "ffmpeg-h264"))]
use craft_video::h264::{
    Encoder as H264Encoder, EncoderConfig as H264Config, Packet, PacketFormat, Preset, Profile,
    RateControl, YuvFrame,
};
use psd_shared::taxonomy_common_vo::{FilePath, FrameCount};

use crate::contract_renderer_protocol::IVideoEncoderProtocol;
use crate::taxonomy_renderer_constant::PROGRESS_REPORT_INTERVAL;
use crate::taxonomy_renderer_error::RendererError;
#[cfg(not(feature = "ffmpeg-h264"))]
use crate::taxonomy_renderer_vo::EncodingConfig;
use crate::taxonomy_renderer_vo::{EncoderProgressCallback, EncoderProgressVO, RecordingParams};
#[cfg(feature = "ffmpeg-h264")]
use crate::utility_encode_args::build_ffmpeg_command_args;
use crate::utility_encode_args::{
    normalize_video_dimensions, prepare_output_file, prepare_output_sequence,
    resolve_encoding_config,
};

// ─── Block 1: Module Declaration ───

enum SessionBackend {
    #[cfg(not(feature = "ffmpeg-h264"))]
    Mp4 {
        encoder: Box<H264Encoder>,
        writer: Box<Mp4Writer<File>>,
        track_id: usize,
        frame_duration: u32,
    },
    Png {
        output_dir: PathBuf,
    },
    #[cfg(feature = "ffmpeg-h264")]
    FfmpegFallback {
        child: std::process::Child,
    },
}

struct EncoderState {
    backend: Option<SessionBackend>,
    output_path: PathBuf,
    size: (usize, usize),
    fps: f32,
    codec: String,
    frame_count: usize,
    target_frames: Option<usize>,
    progress_callback: Option<EncoderProgressCallback>,
}

/// Sequential video encoder backed by `craft-gpu-yuv` + `craft-video` + `craft-media`.
pub struct CapabilitiesVideoEncoder {
    #[cfg(feature = "ffmpeg-h264")]
    ffmpeg_path: String,
    state: Mutex<EncoderState>,
}

// ─── Block 2: Module Contract ───

impl IVideoEncoderProtocol for CapabilitiesVideoEncoder {
    fn start_recording(&self, request: &RecordingParams) -> Result<(), RendererError> {
        let mut guard = self.state.lock().map_err(|_| {
            RendererError::VideoEncoding("Video encoder state lock poisoned".to_owned())
        })?;
        if guard.backend.is_some() {
            return Err(RendererError::VideoEncoding(
                "Recording already in progress. Call save() or cancel() first.".to_owned(),
            ));
        }

        let norm_size = normalize_video_dimensions(request.size);
        let enc_cfg = resolve_encoding_config(
            if request.png_sequence {
                "png"
            } else {
                &request.codec
            },
            request.config.as_ref(),
            Some(request.crf),
            Some(&request.preset),
        );
        #[cfg(not(feature = "ffmpeg-h264"))]
        if !request.png_sequence {
            let codec_key = enc_cfg.codec.trim().to_ascii_lowercase();
            if !matches!(codec_key.as_str(), "libx264" | "h264" | "avc") {
                return Err(RendererError::CodecSelection(format!(
                    "Unsupported codec '{}' in rust-h264 mode; supported codecs: libx264, h264, avc",
                    enc_cfg.codec
                )));
            }
        }

        let raw_path = PathBuf::from(&request.output_path.value);
        let abs_path = if request.png_sequence {
            prepare_output_sequence(&raw_path)?
        } else {
            prepare_output_file(&raw_path)?
        };

        let backend = if request.png_sequence {
            SessionBackend::Png {
                output_dir: abs_path.clone(),
            }
        } else {
            #[cfg(feature = "ffmpeg-h264")]
            {
                let args = build_ffmpeg_command_args(
                    &self.ffmpeg_path,
                    &abs_path,
                    norm_size,
                    request,
                    &enc_cfg,
                );
                let child = std::process::Command::new(&args[0])
                    .args(&args[1..])
                    .stdin(std::process::Stdio::piped())
                    .stdout(std::process::Stdio::null())
                    .stderr(std::process::Stdio::piped())
                    .spawn()
                    .map_err(|err| {
                        RendererError::VideoEncoding(format!(
                            "Failed to spawn ffmpeg fallback '{}': {err}",
                            self.ffmpeg_path
                        ))
                    })?;
                SessionBackend::FfmpegFallback { child }
            }
            #[cfg(not(feature = "ffmpeg-h264"))]
            {
                let fps_num = (request.fps.round() as u32).max(1);
                let encoder =
                    Self::build_h264_encoder(norm_size.0, norm_size.1, request.fps, &enc_cfg)?;
                let (writer, track_id) =
                    Self::build_mp4_writer(&abs_path, &encoder, norm_size.0, norm_size.1, fps_num)?;
                SessionBackend::Mp4 {
                    encoder: Box::new(encoder),
                    writer: Box::new(writer),
                    track_id,
                    frame_duration: 1000,
                }
            }
        };

        guard.backend = Some(backend);
        guard.output_path = abs_path;
        guard.size = norm_size;
        guard.fps = request.fps;
        guard.codec = enc_cfg.codec;
        guard.frame_count = 0;
        guard.target_frames = request.target_frames;
        guard.progress_callback = request.progress_callback.clone();
        let event = Self::prepare_progress(&guard, "started");
        drop(guard);
        if let Some((cb, snap)) = event {
            cb(snap);
        }
        Ok(())
    }

    fn add_frame(&self, raw_bytes: &[u8]) -> Result<(), RendererError> {
        let mut guard = self.state.lock().map_err(|_| {
            RendererError::VideoEncoding("Video encoder state lock poisoned".to_owned())
        })?;
        let (w, h) = guard.size;
        let expected = w.saturating_mul(h).saturating_mul(4);
        if raw_bytes.len() != expected {
            return Err(RendererError::VideoEncoding(format!(
                "RGBA frame byte length {} does not match {}x{}x4 ({expected})",
                raw_bytes.len(),
                w,
                h
            )));
        }
        let frame_idx = guard.frame_count;

        let backend = guard.backend.as_mut().ok_or_else(|| {
            RendererError::VideoEncoding(
                "Recording not started. Call start_recording() first.".to_owned(),
            )
        })?;

        match backend {
            #[cfg(not(feature = "ffmpeg-h264"))]
            SessionBackend::Mp4 {
                encoder,
                writer,
                track_id,
                frame_duration,
            } => {
                let yuv_bytes = if w.is_multiple_of(2) && h.is_multiple_of(2) {
                    rgba_to_i420_bt709_limited_parallel(raw_bytes, w, h)
                } else {
                    let conversion = Conversion::new(Format::I420, Matrix::Bt709, Range::Limited);
                    rgba_to_yuv_cpu(
                        raw_bytes, w as u32, h as u32, conversion, w as u32, h as u32,
                    )
                    .map_err(|err| {
                        RendererError::VideoEncoding(format!("YUV convert failed: {err}"))
                    })?
                };

                let y_len = w * h;
                let uv_len = (w / 2) * (h / 2);
                let required_len = y_len + 2 * uv_len;
                if yuv_bytes.len() < required_len {
                    return Err(RendererError::VideoEncoding(format!(
                        "YUV buffer length {} is smaller than expected {required_len}",
                        yuv_bytes.len()
                    )));
                }
                let y_plane = &yuv_bytes[..y_len];
                let u_plane = &yuv_bytes[y_len..y_len + uv_len];
                let v_plane = &yuv_bytes[y_len + uv_len..required_len];

                let yuv_frame = YuvFrame {
                    y: y_plane,
                    u: u_plane,
                    v: v_plane,
                    y_stride: w,
                    uv_stride: w / 2,
                };
                let packets = encoder
                    .encode(&yuv_frame, frame_idx as i64)
                    .map_err(|err| {
                        RendererError::VideoEncoding(format!("H.264 encode failed: {err}"))
                    })?;
                Self::write_h264_packets(
                    writer,
                    *track_id,
                    *frame_duration,
                    &packets,
                    "MP4 write_sample failed",
                )?;
            }
            SessionBackend::Png { output_dir } => {
                let img = image::RgbaImage::from_raw(w as u32, h as u32, raw_bytes.to_vec())
                    .ok_or_else(|| {
                        RendererError::VideoEncoding("Invalid RGBA dimensions for PNG".to_owned())
                    })?;
                let frame_path = output_dir.join(format!("frame_{:06}.png", frame_idx + 1));
                img.save(&frame_path)?;
            }
            #[cfg(feature = "ffmpeg-h264")]
            SessionBackend::FfmpegFallback { child } => {
                use std::io::Write;
                let stdin = child.stdin.as_mut().ok_or_else(|| {
                    RendererError::VideoEncoding("FFmpeg fallback stdin unavailable".to_owned())
                })?;
                stdin.write_all(raw_bytes)?;
            }
        }

        guard.frame_count += 1;
        let event = if guard.frame_count.is_multiple_of(PROGRESS_REPORT_INTERVAL) {
            Self::prepare_progress(&guard, "encoding")
        } else {
            None
        };
        drop(guard);
        if let Some((cb, snap)) = event {
            cb(snap);
        }
        Ok(())
    }

    fn save(&self) -> Result<FilePath, RendererError> {
        let mut guard = self.state.lock().map_err(|_| {
            RendererError::VideoEncoding("Video encoder state lock poisoned".to_owned())
        })?;
        let backend = guard
            .backend
            .take()
            .ok_or_else(|| RendererError::VideoEncoding("No recording in progress.".to_owned()))?;
        let output_path = guard.output_path.clone();
        let finalizing_event = Self::prepare_progress(&guard, "finalizing");
        let completed_event = Self::prepare_progress(&guard, "completed");
        drop(guard);

        if let Some((cb, snap)) = finalizing_event {
            cb(snap);
        }

        match backend {
            #[cfg(not(feature = "ffmpeg-h264"))]
            SessionBackend::Mp4 {
                mut encoder,
                mut writer,
                track_id,
                frame_duration,
            } => {
                let flushed = encoder.flush();
                Self::write_h264_packets(
                    &mut writer,
                    track_id,
                    frame_duration,
                    &flushed,
                    "MP4 flush write failed",
                )?;
                writer.finish_faststart().map_err(|err| {
                    RendererError::VideoEncoding(format!("MP4 finish_faststart failed: {err}"))
                })?;
            }
            SessionBackend::Png { .. } => {}
            #[cfg(feature = "ffmpeg-h264")]
            SessionBackend::FfmpegFallback { mut child } => {
                drop(child.stdin.take());
                let output = child.wait_with_output()?;
                if !output.status.success() {
                    let stderr = String::from_utf8_lossy(&output.stderr);
                    return Err(RendererError::VideoEncoding(format!(
                        "FFmpeg fallback failed: {stderr}"
                    )));
                }
            }
        }

        if let Some((cb, snap)) = completed_event {
            cb(snap);
        }
        Ok(FilePath::new(output_path.display().to_string()))
    }

    fn cancel(&self) {
        let event = if let Ok(mut guard) = self.state.lock() {
            let was_recording = guard.backend.is_some();
            if let Some(backend) = guard.backend.take() {
                #[cfg(feature = "ffmpeg-h264")]
                if let SessionBackend::FfmpegFallback { mut child } = backend {
                    let _ = child.kill();
                    let _ = child.wait();
                }
                #[cfg(not(feature = "ffmpeg-h264"))]
                drop(backend);
            }
            if was_recording && !guard.output_path.as_os_str().is_empty() {
                if guard.output_path.is_dir() {
                    let _ = std::fs::remove_dir_all(&guard.output_path);
                } else if guard.output_path.exists() {
                    let _ = std::fs::remove_file(&guard.output_path);
                }
            }
            guard.frame_count = 0;
            Self::prepare_progress(&guard, "cancelled")
        } else {
            None
        };
        if let Some((cb, snap)) = event {
            cb(snap);
        }
    }

    fn get_progress(&self) -> EncoderProgressVO {
        match self.state.lock() {
            Ok(guard) => Self::snapshot_from_state(&guard, "encoding"),
            Err(_) => Self::snapshot_from_state(&EncoderState::default(), "error"),
        }
    }

    fn frame_count(&self) -> FrameCount {
        let count = self.state.lock().map(|g| g.frame_count).unwrap_or(0);
        FrameCount::new(count as u64)
    }
}

// ─── Block 3: Module Helpers ───

impl Default for EncoderState {
    fn default() -> Self {
        Self {
            backend: None,
            output_path: PathBuf::new(),
            size: (0, 0),
            fps: 30.0,
            codec: "libx264".to_owned(),
            frame_count: 0,
            target_frames: None,
            progress_callback: None,
        }
    }
}

impl Default for CapabilitiesVideoEncoder {
    fn default() -> Self {
        Self::new("ffmpeg")
    }
}

impl CapabilitiesVideoEncoder {
    /// Create a new video encoder capability.
    #[must_use]
    pub fn new(ffmpeg_path: impl Into<String>) -> Self {
        #[cfg(not(feature = "ffmpeg-h264"))]
        let _ = ffmpeg_path.into();
        Self {
            #[cfg(feature = "ffmpeg-h264")]
            ffmpeg_path: ffmpeg_path.into(),
            state: Mutex::new(EncoderState::default()),
        }
    }

    #[cfg(not(feature = "ffmpeg-h264"))]
    fn map_preset(preset: &str) -> Preset {
        match preset.trim().to_ascii_lowercase().as_str() {
            "ultrafast" | "superfast" | "veryfast" | "faster" | "fast" => Preset::Speed,
            "slow" | "slower" | "veryslow" => Preset::Quality,
            _ => Preset::Balanced,
        }
    }

    #[cfg(not(feature = "ffmpeg-h264"))]
    fn build_h264_encoder(
        width: usize,
        height: usize,
        fps: f32,
        cfg: &EncodingConfig,
    ) -> Result<H264Encoder, RendererError> {
        let fps_num = (fps.round() as u32).max(1);
        let mut h264_cfg = H264Config::new(width as u32, height as u32, fps_num, 1);
        h264_cfg.profile = Profile::High;
        h264_cfg.preset = Self::map_preset(&cfg.preset);
        h264_cfg.rate = RateControl::Crf(f32::from(cfg.crf));
        h264_cfg.bframes = 0;
        h264_cfg.keyint = (fps_num * 2).max(30);
        h264_cfg.format = PacketFormat::LengthPrefixed;
        H264Encoder::new(h264_cfg).map_err(|err| {
            RendererError::VideoEncoding(format!("H.264 encoder init failed: {err}"))
        })
    }

    #[cfg(not(feature = "ffmpeg-h264"))]
    fn build_mp4_writer(
        output_path: &PathBuf,
        encoder: &H264Encoder,
        width: usize,
        height: usize,
        fps_num: u32,
    ) -> Result<(Mp4Writer<File>, usize), RendererError> {
        let file = std::fs::OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(true)
            .open(output_path)?;
        let opts = WriterOptions::new(Brand::Mp4);
        let mut writer = Mp4Writer::new(file, opts).map_err(|err| {
            RendererError::VideoEncoding(format!("MP4 writer init failed: {err}"))
        })?;

        let avcc_bytes = encoder.avcc();
        let avc_cfg = AvcConfig::parse(&avcc_bytes)
            .map_err(|err| RendererError::VideoEncoding(format!("Invalid avcC config: {err}")))?;
        let entry = SampleEntry::avc(avc_cfg, width as u16, height as u16);
        let timescale = fps_num.saturating_mul(1000).max(1000);
        let track_id = writer
            .add_track(TrackConfig::new(entry, timescale))
            .map_err(|err| RendererError::VideoEncoding(format!("MP4 add_track failed: {err}")))?;
        Ok((writer, track_id))
    }

    #[cfg(not(feature = "ffmpeg-h264"))]
    fn write_h264_packets(
        writer: &mut Mp4Writer<File>,
        track_id: usize,
        frame_duration: u32,
        packets: &[Packet],
        context: &str,
    ) -> Result<(), RendererError> {
        for pkt in packets {
            let comp_offset = i32::try_from(pkt.pts - pkt.dts).unwrap_or(0);
            writer
                .write_sample(
                    track_id,
                    WriteSample {
                        data: &pkt.data,
                        duration: frame_duration,
                        composition_offset: comp_offset,
                        is_sync: pkt.keyframe,
                    },
                )
                .map_err(|err| RendererError::VideoEncoding(format!("{context}: {err}")))?;
        }
        Ok(())
    }

    fn prepare_progress(
        state: &EncoderState,
        status: &str,
    ) -> Option<(EncoderProgressCallback, EncoderProgressVO)> {
        let cb = state.progress_callback.as_ref()?.clone();
        let snapshot = Self::snapshot_from_state(state, status);
        Some((cb, snapshot))
    }

    fn snapshot_from_state(state: &EncoderState, status: &str) -> EncoderProgressVO {
        let duration = if state.fps > 0.0 {
            state.frame_count as f64 / f64::from(state.fps)
        } else {
            0.0
        };
        let progress_percent = state.target_frames.and_then(|t| {
            if t > 0 {
                Some(((state.frame_count as f64 / t as f64) * 100.0).min(100.0))
            } else {
                None
            }
        });
        EncoderProgressVO {
            frame_count: state.frame_count,
            duration,
            fps: state.fps,
            size: state.size,
            codec: state.codec.clone(),
            output_path: state.output_path.display().to_string(),
            is_recording: state.backend.is_some(),
            target_frames: state.target_frames,
            progress_percent,
            status: status.to_owned(),
        }
    }
}

/// Parallel BT.709 limited-range RGBA8 -> I420 (YUV420p) conversion, matching `effectcraft-export`.
#[cfg(not(feature = "ffmpeg-h264"))]
fn rgba_to_i420_bt709_limited_parallel(rgba: &[u8], w: usize, h: usize) -> Vec<u8> {
    use rayon::prelude::*;

    let cw = w / 2;
    let ch = h / 2;
    let y_len = w * h;
    let uv_len = cw * ch;
    let mut out = vec![0u8; y_len + 2 * uv_len];
    let (y_plane, uv_planes) = out.split_at_mut(y_len);
    let (u_plane, v_plane) = uv_planes.split_at_mut(uv_len);

    y_plane
        .par_chunks_mut(w * 2)
        .zip(u_plane.par_chunks_mut(cw))
        .zip(v_plane.par_chunks_mut(cw))
        .enumerate()
        .for_each(|(cy, ((y_rows, u_row), v_row))| {
            let row0 = cy * 2;
            let row1 = row0 + 1;
            let src0 = &rgba[row0 * w * 4..(row0 + 1) * w * 4];
            let src1 = &rgba[row1 * w * 4..(row1 + 1) * w * 4];
            let (y0, y1) = y_rows.split_at_mut(w);

            for cx in 0..cw {
                let x0 = cx * 2;
                let x1 = x0 + 1;
                let mut u_sum = 0i32;
                let mut v_sum = 0i32;

                for (src_row, y_dst) in [(src0, &mut *y0), (src1, &mut *y1)] {
                    for x in [x0, x1] {
                        let p = x * 4;
                        let r = i32::from(src_row[p]);
                        let g = i32::from(src_row[p + 1]);
                        let b = i32::from(src_row[p + 2]);
                        // BT.709 limited range (fixed-point * 65536)
                        let y_val = (11966 * r + 40254 * g + 4064 * b + (16 << 16) + 32768) >> 16;
                        y_dst[x] = y_val.clamp(16, 235) as u8;
                        u_sum += -6596 * r - 22192 * g + 28788 * b;
                        v_sum += 28788 * r - 26149 * g - 2639 * b;
                    }
                }
                u_row[cx] = (((u_sum >> 2) + (128 << 16) + 32768) >> 16).clamp(16, 240) as u8;
                v_row[cx] = (((v_sum >> 2) + (128 << 16) + 32768) >> 16).clamp(16, 240) as u8;
            }
        });

    out
}
