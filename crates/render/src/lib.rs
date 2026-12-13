//! L2 Render feature member for `psd-timelapse`.
//!
//! Consumes the immutable `SceneFrame` stream from `psd-compositor`,
//! rasterizes frames through `craft-gpu-wgpu` / `craft-gpu-null` (or the
//! `psd-compositor` CPU software rasterizer fallback) with adaptive
//! camera-relative motion blur in linear light, converts RGBA to I420 YUV via
//! `craft-gpu-yuv`, and encodes H.264 MP4 via `craft-video` + `craft-media`.

#![forbid(unsafe_code)]

pub mod agent_renderer_orchestrator;
pub mod capabilities_frame_rasterizer;
pub mod capabilities_rasterizer_adapter;
pub mod capabilities_render_context;
pub mod capabilities_renderer_runner;
pub mod capabilities_surface_digest;
pub mod capabilities_surface_manager;
pub mod capabilities_video_encoder;
pub mod contract_renderer_aggregate;
pub mod contract_renderer_protocol;
pub mod root_render_container;
pub mod taxonomy_renderer_blend_vo;
pub mod taxonomy_renderer_constant;
pub mod taxonomy_renderer_egl_vo;
pub mod taxonomy_renderer_error;
pub mod taxonomy_renderer_fbo_accum_vo;
pub mod taxonomy_renderer_fbo_vo;
pub mod taxonomy_renderer_gl_vo;
pub mod taxonomy_renderer_gpu_interp_vo;
pub mod taxonomy_renderer_pbo_vo;
pub mod taxonomy_renderer_ui_composite_vo;
pub mod taxonomy_renderer_vo;
pub mod utility_camera_relative_motion_blur;
pub mod utility_encode_args;
pub mod utility_gpu_rasterizer;
pub mod utility_gpu_shaders;

pub use agent_renderer_orchestrator::RendererOrchestrator;
pub use capabilities_frame_rasterizer::CapabilitiesFrameRasterizer;
pub use capabilities_rasterizer_adapter::CapabilitiesRasterizerAdapter;
pub use capabilities_render_context::CapabilitiesRenderContext;
pub use capabilities_renderer_runner::CapabilitiesRendererRunner;
pub use capabilities_surface_digest::CapabilitiesSurfaceDigest;
pub use capabilities_surface_manager::CapabilitiesSurfaceManager;
pub use capabilities_video_encoder::CapabilitiesVideoEncoder;
pub use contract_renderer_aggregate::{RendererAggregate, RendererDependencies};
pub use contract_renderer_protocol::{
    IFrameRasterizerProtocol, IRenderContextProtocol, IRendererProtocol, ISurfaceManagerProtocol,
    IVideoEncoderProtocol,
};
pub use root_render_container::{RenderContainer, build_renderer_orchestrator};
pub use taxonomy_renderer_blend_vo::{
    BlendDispatchMode, blend_dispatch_mode, composite_layer_rgba,
};
pub use taxonomy_renderer_constant::{
    CANCEL_WAIT_TIMEOUT_SECONDS, CRF_CAPABLE_CODECS, DEFAULT_ENCODE_TIMEOUT_SECONDS,
    DEFAULT_PIXEL_FORMAT, FALLBACK_CRF, FALLBACK_PRESET, FASTSTART_CODECS, GPU_TEXTURE_CACHE_LIMIT,
    MAX_TEXTURE_PIXELS, MOTION_BLUR_CHUNK_ROWS, MOTION_BLUR_GAMMA, MOTION_BLUR_HIGH_VELOCITY_PX,
    MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO, MOTION_BLUR_LOW_VELOCITY_PX,
    PERSPECTIVE_COEFF_CACHE_LIMIT, PROGRESS_REPORT_INTERVAL, RENDER_TEXTURE_CACHE_LIMIT,
    VAAPI_DEVICE_PATH, WGSL_ACCUM_SHADER, WGSL_QUAD_FRAGMENT_SHADER, WGSL_QUAD_VERTEX_SHADER,
    WGSL_RESOLVE_SHADER,
};
pub use taxonomy_renderer_egl_vo::{DevicePreferenceKind, EglPipelineState};
pub use taxonomy_renderer_error::RendererError;
pub use taxonomy_renderer_fbo_accum_vo::{FboAccumStateVO, accumulate_rgba_linear_light};
pub use taxonomy_renderer_fbo_vo::{
    FboAttachmentFormat, FboPairVO, FboSpecVO, create_accum_fbo_spec,
};
pub use taxonomy_renderer_gl_vo::{
    QUAD_INDICES, QUAD_VERTICES, QuadVertexVO, ShaderProgramSpec, UniformBlockVO,
    mvp_matrix_for_layer,
};
pub use taxonomy_renderer_gpu_interp_vo::{
    GpuInterpBatchVO, GpuInterpSampleVO, lerp_layer_matrix, lerp_view_projection,
};
pub use taxonomy_renderer_pbo_vo::{PboRingBufferVO, PboSlotState};
pub use taxonomy_renderer_ui_composite_vo::{
    UiCompositeQuadVO, blit_sprite_centered, composite_interaction_sprites,
};
pub use taxonomy_renderer_vo::{
    AspectRatio, EncoderProgressCallback, EncoderProgressVO, EncodingConfig, FrameBufferBytesVO,
    InteractionSpriteVO, Mat4, RecordingParams, RenderBackendKind, RenderContextVO,
    RenderDeviceConfigVO, RenderResultVO, RenderSessionVO, RendererOperationVO,
    RendererProgressCallback, RendererRequestVO, RendererResponseVO, SurfaceHandleVO,
    apply_mask_and_opacity, blank_texture, image_content_digest, invalidate_digest_cache,
    layer_cache_key, layer_model_matrix_mat4, lerp_model_matrix_mat4, look_at_mat4, mat4_mul,
    perspective_mat4, resolve_layer_pixels, scale_mat4, translation_mat4,
};
pub use utility_camera_relative_motion_blur::{
    accumulate_linear_light, centered_shutter_samples, interpolate_scene_frame,
    shutter_sample_pairs,
};
pub use utility_encode_args::{
    build_ffmpeg_command_args, encoding_timeout_seconds, normalize_video_dimensions,
    prepare_output_file, prepare_output_sequence, resolve_encoding_config,
};
pub use utility_gpu_rasterizer::{
    gpu_pipeline_snapshot, init_gpu_pipeline, probe_gpu_backend, release_gpu_pipeline,
    render_batch_accumulated_gpu, render_batch_gpu, render_frame_gpu, render_interp_gpu,
};
pub use utility_gpu_shaders::{
    accum_shader_spec, quad_shader_spec, resolve_shader_spec, validate_shader_spec,
};
