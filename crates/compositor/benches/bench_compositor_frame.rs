//! Benchmark suite for `psd-compositor` CPU frame rasterization and warp math.

use std::collections::HashMap;
use std::hint::black_box;
use std::sync::Arc;
use std::time::{Duration, Instant};

use image::{ImageBuffer, Rgba, RgbaImage};
use psd_compositor::contract_compositor_protocol::ICompositorFrameCompositionProtocol;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::taxonomy_compositor_vo::{
    CanvasMapping, CompositedSceneVO, ScreenSpaceTransform,
};
use psd_compositor::{
    CapabilitiesCameraProjection, CapabilitiesCompositorFrameComposition, CapabilitiesDesignMockup,
    CapabilitiesInteractionUI, blend_nonnormal, find_perspective_coeffs, render_scene_software,
};

fn bench_case<F: FnMut() -> usize>(name: &str, warmup: usize, iterations: usize, mut f: F) {
    assert!(iterations > 0, "benchmark iterations must be > 0");
    let mut acc = 0usize;
    for _ in 0..warmup {
        acc = acc.wrapping_add(f());
    }
    let _ = black_box(acc);

    let mut samples: Vec<Duration> = Vec::with_capacity(iterations);
    let mut measured = 0usize;
    for _ in 0..iterations {
        let start = Instant::now();
        measured = measured.wrapping_add(f());
        samples.push(start.elapsed());
    }
    let _ = black_box(measured);

    samples.sort_unstable();
    let min_ms = samples[0].as_secs_f64() * 1000.0;
    let median_ms = samples[iterations / 2].as_secs_f64() * 1000.0;
    let mean_ms =
        (samples.iter().map(Duration::as_secs_f64).sum::<f64>() * 1000.0) / (iterations as f64);
    println!(
        "bench_compositor_frame::{name}: {iterations} iters (min={min_ms:.3} ms, median={median_ms:.3} ms, mean={mean_ms:.3} ms)"
    );
}

fn main() {
    let mut layer =
        SceneLayer::new("art", "Art", SceneLayerKind::Design, String::new()).expect("valid layer");
    layer.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, 0.0),
        Default::default(),
        Scale3::new(1.0, 1.0, 1.0),
    );
    layer.image_data = Some(ImageBuffer::from_pixel(
        128,
        128,
        Rgba([120, 180, 220, 255]),
    ));
    let frame =
        SceneFrame::new(vec![layer], CameraState::canonical(), (256, 256), 0).expect("valid frame");

    bench_case("software_rasterize_256x256", 2, 20, || {
        let img = render_scene_software(black_box(&frame), None);
        img.as_raw().len()
    });

    let base = ImageBuffer::from_pixel(128, 128, Rgba([200, 150, 100, 255]));
    let ovl = ImageBuffer::from_pixel(128, 128, Rgba([100, 120, 180, 200]));
    bench_case("blend_nonnormal_multiply_128x128", 2, 50, || {
        let out = blend_nonnormal(black_box(&base), black_box(&ovl), "multiply").expect("blend");
        out.as_raw().len()
    });

    let src = [(0.0, 0.0), (0.0, 128.0), (128.0, 128.0), (128.0, 0.0)];
    let dst = [(10.0, 12.0), (8.0, 130.0), (140.0, 126.0), (132.0, 14.0)];
    bench_case("find_perspective_coeffs", 5, 200, || {
        let coeffs = find_perspective_coeffs(black_box(src), black_box(dst));
        coeffs.len()
    });

    let mut bg = SceneLayer::new("bg", "BG", SceneLayerKind::Canvas, String::new()).expect("bg");
    bg.image_data = Some(RgbaImage::from_pixel(64, 64, Rgba([20, 20, 20, 255])));
    let mut canvas =
        SceneLayer::new("canvas", "Canvas", SceneLayerKind::Canvas, String::new()).expect("canvas");
    canvas.image_data = Some(RgbaImage::from_pixel(64, 64, Rgba([240, 240, 240, 255])));
    let mapping = CanvasMapping::from_scene_bounds((256, 256), (64, 64), (0, 0), None);
    let screen_transform = ScreenSpaceTransform::from_source_bounds(
        (0.0, 0.0, 64.0, 64.0),
        (0.0, 0.0, 256.0, 256.0),
        1.0,
    )
    .expect("screen transform");
    let scene = CompositedSceneVO {
        source_path: std::path::PathBuf::from("bench.psd"),
        work_dir: std::path::PathBuf::from("work"),
        ecproj_path: std::path::PathBuf::from("work/psd-timelapse.ecproj"),
        scripting_manifest_path: std::path::PathBuf::from("s.json"),
        animator_manifest_path: std::path::PathBuf::from("a.json"),
        output_size: (256, 256),
        fps: 30.0,
        total_frames: 10,
        scene_tex_dir: std::path::PathBuf::from("tex"),
        manifest_layers: vec![],
        animator_layers: HashMap::new(),
        layer_images: HashMap::new(),
        canvas_size: (64, 64),
        scene_origin: (0, 0),
        design_mockup_layers: vec![],
        background_plane: bg,
        canvas_plane: canvas,
        runtime_document_rect: (0, 0, 256, 256),
        doc_canvas_rect: mapping.document_rect,
        screen_transform,
        mapping,
        camera_distance: 1800.0,
        scene_fit_scale: 1.0,
        ui_scale: 1.0,
    };
    let composer = CapabilitiesCompositorFrameComposition::new(
        Arc::new(CapabilitiesInteractionUI::new()),
        Arc::new(CapabilitiesDesignMockup::new()),
        Arc::new(CapabilitiesCameraProjection::new()),
    );
    bench_case("build_scene_frame", 2, 50, || {
        let built = composer
            .build_scene_frame(black_box(&scene), 0)
            .expect("build_scene_frame");
        built.layers.len()
    });
}
