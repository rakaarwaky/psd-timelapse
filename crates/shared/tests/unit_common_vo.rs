use std::str::FromStr;

use psd_shared::{
    APP_NAME, BlendMode, Bounds, CANVAS_CENTER_X, CANVAS_CENTER_Y, DEFAULT_FPS, DEFAULT_FRAME_RATE,
    DEFAULT_HEIGHT, DEFAULT_LOG_LEVEL, DEFAULT_OUTPUT_SIZE, DEFAULT_WIDTH, Duration, FPS, FilePath,
    FrameCount, FrameRate, LOG_FILE_BACKUP_COUNT, LOG_FILE_MAX_BYTES, LOGGER_NAME, ManifestPathVO,
    Opacity, PsdFilePathVO, Rect2D, Uuid, VALID_LOG_LEVELS,
};

#[test]
fn common_constants_match_locked_spec() {
    assert_eq!(APP_NAME, "psd-timelapse");
    assert_eq!(DEFAULT_WIDTH, 1080);
    assert_eq!(DEFAULT_HEIGHT, 1920);
    assert_eq!(DEFAULT_OUTPUT_SIZE, (1080, 1920));
    assert_eq!(CANVAS_CENTER_X, 960.0);
    assert_eq!(CANVAS_CENTER_Y, 540.0);
    assert_eq!(DEFAULT_FPS, 30);
    assert_eq!(DEFAULT_FRAME_RATE, 30.0);
    assert_eq!(FPS, 30.0);
    assert_eq!(LOGGER_NAME, "psd_timelapse");
    assert_eq!(DEFAULT_LOG_LEVEL, "INFO");
    assert_eq!(LOG_FILE_MAX_BYTES, 5 * 1024 * 1024);
    assert_eq!(LOG_FILE_BACKUP_COUNT, 3);
    assert!(VALID_LOG_LEVELS.contains(&"INFO"));
    assert!(VALID_LOG_LEVELS.contains(&"CRITICAL"));
}

#[test]
fn primitive_value_objects_defaults_and_methods() {
    let id1 = Uuid::new();
    let id2 = Uuid::new();
    assert_ne!(id1, id2);
    assert_eq!(id1.to_string().len(), 36);

    let fp = FilePath::new("/tmp/sample.psd");
    assert_eq!(fp.to_string(), "/tmp/sample.psd");

    let dur = Duration::from_seconds(2.5);
    assert_eq!(dur.seconds, 2.5);

    let fc = FrameCount::new(90);
    assert_eq!(fc.value, 90);

    let fr = FrameRate::default();
    assert_eq!(fr.fps, 30.0);

    let rect = Rect2D {
        x: 10.0,
        y: 20.0,
        width: 100.0,
        height: 200.0,
    };
    assert_eq!(rect.width, 100.0);

    let bounds = Bounds {
        x: 0.0,
        y: 0.0,
        width: 12.5,
        height: 4.0,
        angle_degrees: 15.0,
    };
    assert_eq!(bounds.area(), 50.0);

    assert_eq!(Opacity::full().value, 1.0);
    assert_eq!(Opacity::default(), Opacity::full());
}

#[test]
fn blend_mode_all_variants_round_trip() {
    let all = [
        BlendMode::Normal,
        BlendMode::Dissolve,
        BlendMode::Darken,
        BlendMode::Multiply,
        BlendMode::ColorBurn,
        BlendMode::LinearBurn,
        BlendMode::Lighten,
        BlendMode::Screen,
        BlendMode::ColorDodge,
        BlendMode::LinearDodge,
        BlendMode::Overlay,
        BlendMode::SoftLight,
        BlendMode::HardLight,
        BlendMode::VividLight,
        BlendMode::Difference,
        BlendMode::Exclusion,
        BlendMode::Hue,
        BlendMode::Saturation,
        BlendMode::Color,
        BlendMode::Luminosity,
    ];
    for mode in all {
        let rendered = mode.to_string();
        assert_eq!(rendered, mode.as_str());
        let parsed = BlendMode::from_str(&rendered);
        assert_eq!(parsed, Ok(mode));
    }
    assert!(BlendMode::from_str("nonexistent_mode").is_err());
}

#[test]
fn path_value_objects_display_and_equality() {
    let psd = PsdFilePathVO::new("/work/design.psd");
    let manifest = ManifestPathVO::new("/work/manifest.json");
    assert_eq!(psd.to_string(), "/work/design.psd");
    assert_eq!(manifest.to_string(), "/work/manifest.json");
}
