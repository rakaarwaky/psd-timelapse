//! Renderer capability implementing `IRendererProtocol`.
//!
//! Mirrors `modules/renderer/src/capabilities_renderer_runner.py`.

use std::path::Path;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use psd_compositor::taxonomy_compositor_scene_vo::SceneFrame;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};

use crate::contract_renderer_protocol::{
    IFrameRasterizerProtocol, IRenderContextProtocol, IRendererProtocol, ISurfaceManagerProtocol,
    IVideoEncoderProtocol,
};
use crate::taxonomy_renderer_constant::PROGRESS_REPORT_INTERVAL;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{
    AspectRatio, EncoderProgressVO, RecordingParams, RenderBackendKind, RenderDeviceConfigVO,
    RenderResultVO, RendererProgressCallback, invalidate_digest_cache,
};
use crate::utility_camera_relative_motion_blur::centered_shutter_samples;
use crate::utility_encode_args::normalize_video_dimensions;

// ─── Block 1: Module Declaration ───

/// Per-stage Renderer verbs: render, cancel, and progress.
pub struct CapabilitiesRendererRunner {
    render_context: Arc<dyn IRenderContextProtocol>,
    surface_manager: Arc<dyn ISurfaceManagerProtocol>,
    frame_rasterizer: Arc<dyn IFrameRasterizerProtocol>,
    video_encoder: Arc<dyn IVideoEncoderProtocol>,
    active: AtomicBool,
    cancelled: AtomicBool,
    progress_callback: Mutex<Option<RendererProgressCallback>>,
}

// ─── Block 2: Module Contract ───

impl IRendererProtocol for CapabilitiesRendererRunner {
    fn active(&self) -> bool {
        self.active.load(Ordering::SeqCst)
    }

    fn set_progress_callback(&self, callback: Arc<dyn Fn(PipelineProgress) + Send + Sync>) {
        if let Ok(mut guard) = self.progress_callback.lock() {
            *guard = Some(callback);
        }
    }

    fn cancel(&self) {
        self.cancelled.store(true, Ordering::SeqCst);
    }

    fn render_video(
        &self,
        frames: &mut dyn Iterator<Item = SceneFrame>,
        total_frames: usize,
        fps: f32,
        output_path: &Path,
        config: Option<&PsdToMp4Config>,
        progress_callback: Option<Arc<dyn Fn(PipelineProgress) + Send + Sync>>,
    ) -> Result<RenderResultVO, RendererError> {
        if self
            .active
            .compare_exchange(false, true, Ordering::SeqCst, Ordering::SeqCst)
            .is_err()
        {
            return Err(RendererError::Validation(
                "A renderer pipeline already processes one video".to_owned(),
            ));
        }
        self.cancelled.store(false, Ordering::SeqCst);
        let res = self.execute_render(
            frames,
            total_frames,
            fps,
            output_path,
            config,
            progress_callback,
        );
        self.active.store(false, Ordering::SeqCst);
        res
    }
}

// ─── Block 3: Module Helpers ───

impl CapabilitiesRendererRunner {
    /// Construct a new renderer runner from the four injected capability protocols.
    #[must_use]
    pub fn new(
        render_context: Arc<dyn IRenderContextProtocol>,
        surface_manager: Arc<dyn ISurfaceManagerProtocol>,
        frame_rasterizer: Arc<dyn IFrameRasterizerProtocol>,
        video_encoder: Arc<dyn IVideoEncoderProtocol>,
    ) -> Self {
        Self {
            render_context,
            surface_manager,
            frame_rasterizer,
            video_encoder,
            active: AtomicBool::new(false),
            cancelled: AtomicBool::new(false),
            progress_callback: Mutex::new(None),
        }
    }

    fn emit_progress(&self, stage: PipelineStage, current: usize, total: usize, message: &str) {
        let cb = self
            .progress_callback
            .lock()
            .ok()
            .and_then(|guard| guard.clone());
        if let Some(callback) = cb {
            callback(PipelineProgress::new(
                stage,
                current as u64,
                total as u64,
                message,
            ));
        }
    }

    fn ensure_not_cancelled(&self, output_path: &Path) -> Result<(), RendererError> {
        if !self.cancelled.load(Ordering::SeqCst) {
            return Ok(());
        }
        self.video_encoder.cancel();
        if output_path.is_dir() {
            let _ = std::fs::remove_dir_all(output_path);
        } else if output_path.exists() {
            let _ = std::fs::remove_file(output_path);
        }
        self.emit_progress(PipelineStage::Cancelled, 0, 0, "Render cancelled");
        Err(RendererError::Cancelled(
            "Sequential render cancelled".to_owned(),
        ))
    }

    fn fail_cleanup(&self, message: &str) {
        self.frame_rasterizer.release();
        self.surface_manager.release();
        self.render_context.release_session();
        self.emit_progress(PipelineStage::Failed, 0, 0, message);
    }

    fn execute_render(
        &self,
        frames: &mut dyn Iterator<Item = SceneFrame>,
        total_frames: usize,
        fps: f32,
        output_path: &Path,
        config: Option<&PsdToMp4Config>,
        progress_callback: Option<Arc<dyn Fn(PipelineProgress) + Send + Sync>>,
    ) -> Result<RenderResultVO, RendererError> {
        if total_frames == 0 {
            return Err(RendererError::Validation(
                "Cannot render 0 frames: total_frames must be positive".to_owned(),
            ));
        }
        if !fps.is_finite() || fps < 1.0 {
            return Err(RendererError::Validation(format!(
                "Unsupported fps {fps}: must be >= 1.0 for H.264 output"
            )));
        }
        if let Some(cb) = progress_callback {
            self.set_progress_callback(cb);
        }

        let Some(first_frame) = frames.next() else {
            return Err(RendererError::Validation(format!(
                "Frame stream yielded 0 of {total_frames} declared frames; refusing to finalize a short output"
            )));
        };

        let render_cfg = match config {
            Some(cfg) => cfg.clone(),
            None => {
                let mut cfg = PsdToMp4Config::default();
                if first_frame.output_size.0 > 0 && first_frame.output_size.1 > 0 {
                    cfg.width = first_frame.output_size.0;
                    cfg.height = first_frame.output_size.1;
                }
                cfg
            }
        };
        let norm_size =
            normalize_video_dimensions((render_cfg.width as usize, render_cfg.height as usize));
        let first_size = (
            first_frame.output_size.0 as usize,
            first_frame.output_size.1 as usize,
        );
        if first_size != norm_size {
            return Err(RendererError::Validation(format!(
                "Frame output_size {}x{} does not match normalized encoder dimensions {}x{}",
                first_size.0, first_size.1, norm_size.0, norm_size.1
            )));
        }

        self.emit_progress(
            PipelineStage::Encoding,
            0,
            total_frames,
            "Acquiring render context",
        );
        let dev_cfg =
            RenderDeviceConfigVO::new(render_cfg.width as usize, render_cfg.height as usize)?;
        let session = self.render_context.acquire_session(dev_cfg)?;
        let backend_label = match session.context.backend {
            RenderBackendKind::Gpu => "GPU",
            RenderBackendKind::Cpu => "CPU fallback",
        };
        self.emit_progress(
            PipelineStage::Encoding,
            0,
            total_frames,
            &format!("Render context ready ({backend_label})"),
        );

        let mut rec = RecordingParams::new(
            FilePath::new(output_path.display().to_string()),
            (render_cfg.width as usize, render_cfg.height as usize),
            fps,
        );
        rec.codec = render_cfg.codec.clone();
        rec.crf = render_cfg.crf;
        rec.preset = render_cfg.preset.clone();
        rec.target_frames = Some(total_frames);
        rec.aspect_ratio = Some(AspectRatio::default());
        rec.png_sequence = render_cfg.png_sequence;

        let cb_clone = self.progress_callback.lock().ok().and_then(|g| g.clone());
        if let Some(cb) = cb_clone {
            rec.progress_callback = Some(Arc::new(move |info: EncoderProgressVO| {
                let total = info.target_frames.unwrap_or(0);
                cb(PipelineProgress::new(
                    PipelineStage::Encoding,
                    info.frame_count as u64,
                    total as u64,
                    info.status,
                ));
            }));
        }

        if let Err(err) = self.video_encoder.start_recording(&rec) {
            self.fail_cleanup(&err.to_string());
            return Err(err);
        }

        let mut chained = std::iter::once(first_frame).chain(frames);
        let encoded_count =
            match self.stream_frames(&mut chained, total_frames, norm_size, output_path) {
                Ok(n) => n,
                Err(err) => {
                    self.video_encoder.cancel();
                    if !matches!(err, RendererError::Cancelled(_)) {
                        self.fail_cleanup(&err.to_string());
                    }
                    return Err(err);
                }
            };

        if encoded_count != total_frames {
            self.video_encoder.cancel();
            let err = RendererError::Validation(format!(
                "Frame stream yielded {encoded_count} of {total_frames} declared frames; refusing to finalize a short output"
            ));
            self.fail_cleanup(&err.to_string());
            return Err(err);
        }

        self.ensure_not_cancelled(output_path)?;
        if let Err(err) = self.video_encoder.save() {
            self.fail_cleanup(&err.to_string());
            return Err(err);
        }

        if render_cfg.png_sequence {
            if !output_path.is_dir() {
                let err = RendererError::VideoEncoding(format!(
                    "Encoder did not produce a PNG frames directory: {}",
                    output_path.display()
                ));
                self.fail_cleanup(&err.to_string());
                return Err(err);
            }
        } else if !output_path.is_file()
            || std::fs::metadata(output_path).map(|m| m.len()).unwrap_or(0) == 0
        {
            let err = RendererError::VideoEncoding(format!(
                "Encoder did not produce a non-empty video: {}",
                output_path.display()
            ));
            self.fail_cleanup(&err.to_string());
            return Err(err);
        }

        self.emit_progress(
            PipelineStage::Completed,
            encoded_count,
            total_frames,
            "Render completed",
        );

        Ok(RenderResultVO {
            video_path: output_path.to_path_buf(),
            total_frames: encoded_count,
            fps,
            png_sequence: render_cfg.png_sequence,
        })
    }

    fn stream_frames(
        &self,
        frames: &mut dyn Iterator<Item = SceneFrame>,
        total_frames: usize,
        expected_size: (usize, usize),
        output_path: &Path,
    ) -> Result<usize, RendererError> {
        use rayon::prelude::*;

        const RENDER_BATCH_WINDOW: usize = 4;

        let mut encoded_count = 0usize;
        let mut previous: Option<SceneFrame> = None;
        let mut current = frames.next();
        let mut following = frames.next();

        std::thread::scope(|scope| {
            let (tx, rx) = std::sync::mpsc::sync_channel::<Result<Vec<u8>, RendererError>>(
                RENDER_BATCH_WINDOW,
            );
            let encoder = Arc::clone(&self.video_encoder);

            let encoder_handle = scope.spawn(move || -> Result<usize, RendererError> {
                let mut written = 0usize;
                for msg in rx {
                    let data = msg?;
                    encoder.add_frame(&data)?;
                    written += 1;
                    if written.is_multiple_of(PROGRESS_REPORT_INTERVAL) || written == total_frames {
                        self.emit_progress(
                            PipelineStage::Encoding,
                            written,
                            total_frames,
                            "Encoding frame",
                        );
                    }
                }
                Ok(written)
            });

            let mut producer_err: Option<RendererError> = None;
            while current.is_some() {
                if let Err(err) = self.ensure_not_cancelled(output_path) {
                    producer_err = Some(err);
                    break;
                }

                let mut batch: Vec<(Vec<SceneFrame>, Vec<f32>)> =
                    Vec::with_capacity(RENDER_BATCH_WINDOW);
                while batch.len() < RENDER_BATCH_WINDOW {
                    let Some(curr) = current.take() else {
                        break;
                    };
                    let curr_size = (curr.output_size.0 as usize, curr.output_size.1 as usize);
                    if curr_size != expected_size {
                        producer_err = Some(RendererError::Validation(format!(
                            "Frame {} output_size {}x{} does not match normalized encoder dimensions {}x{}",
                            curr.frame_index,
                            curr_size.0,
                            curr_size.1,
                            expected_size.0,
                            expected_size.1
                        )));
                        break;
                    }
                    let (samples, weights) =
                        centered_shutter_samples(previous.as_ref(), &curr, following.as_ref());
                    batch.push((samples, weights));
                    previous = Some(curr);
                    current = following;
                    following = frames.next();
                }

                if producer_err.is_some() || batch.is_empty() {
                    break;
                }

                let rendered: Vec<Result<Vec<u8>, RendererError>> = batch
                    .par_iter()
                    .map(|(samples, weights)| {
                        let buf = if samples.len() > 1 {
                            self.frame_rasterizer
                                .rasterize_batch_accumulated(samples, weights)?
                        } else {
                            self.frame_rasterizer.rasterize(&samples[0])?
                        };
                        Ok(buf.data)
                    })
                    .collect();

                for item in rendered {
                    if tx.send(item).is_err() {
                        break;
                    }
                }
                invalidate_digest_cache();
            }

            drop(tx);
            let encoder_res = encoder_handle.join().map_err(|_| {
                RendererError::VideoEncoding("Encoder worker thread panicked".to_owned())
            })?;
            if let Some(err) = producer_err {
                return Err(err);
            }
            encoded_count = encoder_res?;
            Ok(encoded_count)
        })
    }
}
