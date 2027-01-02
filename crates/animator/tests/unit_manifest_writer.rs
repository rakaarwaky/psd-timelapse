//! Unit tests for `ManifestWriter` output-path branches and read error paths (AES704).

use psd_animator::{
    AnimatorDomainError, AnimatorManifestVO, BrushManifestBuildVO, CameraFramingConfig,
    CameraManifestBuildVO, CameraTimeline, CameraTransformKeyframe, DragManifestBuildVO,
    IManifestWriterProtocol, ManifestWriter, SimpleLayerVO,
};
use psd_shared::taxonomy_common_vo::FilePath;

fn tiny_manifest() -> AnimatorManifestVO {
    AnimatorManifestVO::new(6, 30.0, 0.2, std::collections::HashMap::new())
}

fn tiny_camera(keyframes: Vec<CameraTransformKeyframe>) -> CameraManifestBuildVO {
    CameraManifestBuildVO {
        framing: CameraFramingConfig {
            scene_size: (1080, 1920),
            scene_origin: (0, 0),
            scene_scale: 1.0,
            camera_distance: 1000.0,
            target_center: (540.0, 960.0),
            output_size: (1080, 1920),
            focal_length: 35.0,
        },
        camera_transform_keyframes: keyframes,
        camera_timeline: CameraTimeline::default(),
        three_d_layers: Vec::new(),
    }
}

fn write_and_expect_error(dir: &std::path::Path, name: &str, raw: &str) -> String {
    let path = dir.join(name);
    std::fs::write(&path, raw).expect("write input");
    let err = ManifestWriter::new()
        .read_scripting_manifest(FilePath::from(path))
        .expect_err("read must fail");
    match err {
        AnimatorDomainError::AnimatorManifest(inner) => inner.to_string(),
        other => panic!("expected AnimatorManifest error, got {other}"),
    }
}

#[test]
fn unit_manifest_writer_explicit_file_written() {
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("explicit.json");
    let written = ManifestWriter::new()
        .create_camera_manifest(
            &tiny_manifest(),
            &tiny_camera(vec![CameraTransformKeyframe::default()]),
            Some(&FilePath::from(out.clone())),
            None,
            None,
        )
        .expect("write explicit file");
    // A file-style output path is renamed to the camera sidecar name.
    let expected = dir.path().join("camera-manifest-explicit.json");
    assert_eq!(written.value, expected.to_string_lossy().into_owned());
    assert!(expected.exists());
}

#[test]
fn unit_manifest_writer_existing_dir_appends_psd_stem_name() {
    let dir = tempfile::tempdir().expect("tempdir");
    let subdir = dir.path().join("out");
    std::fs::create_dir_all(&subdir).expect("mkdir");
    let psd = FilePath::new("/artwork/my-hoodie.psd".to_owned());
    let written = ManifestWriter::new()
        .create_camera_manifest(
            &tiny_manifest(),
            &tiny_camera(vec![CameraTransformKeyframe::default()]),
            Some(&FilePath::from(subdir.clone())),
            Some(&psd),
            None,
        )
        .expect("write into existing dir");
    assert_eq!(
        written.value,
        subdir
            .join("camera-manifest-my-hoodie.json")
            .to_string_lossy()
            .into_owned()
    );
    assert!(subdir.join("camera-manifest-my-hoodie.json").exists());
}

#[test]
fn unit_manifest_writer_trailing_slash_new_dir_appends_timestamp_name() {
    let dir = tempfile::tempdir().expect("tempdir");
    let new_dir = format!("{}/brand-new/", dir.path().display());
    let written = ManifestWriter::new()
        .create_camera_manifest(
            &tiny_manifest(),
            &tiny_camera(vec![CameraTransformKeyframe::default()]),
            Some(&FilePath::new(new_dir)),
            None,
            Some("20240101T010203"),
        )
        .expect("write into not-yet-created dir");
    let expected = dir
        .path()
        .join("brand-new")
        .join("camera-manifest-20240101T010203.json");
    assert_eq!(written.value, expected.to_string_lossy().into_owned());
    assert!(expected.exists());
}

#[test]
fn unit_manifest_writer_xdg_per_psd_layout() {
    // Exercises `XDGPaths::psd_output_dir`: XDG data root → <stem>/manifest/.
    // The path shape is what pins the branch, so we assert on it rather than
    // mutating process env (the workspace forbids `unsafe`).
    let psd = FilePath::new("/artwork/hoodie.psd".to_owned());
    let timestamp = "20240101T000000";
    let written = ManifestWriter::new()
        .create_camera_manifest(
            &tiny_manifest(),
            &tiny_camera(vec![CameraTransformKeyframe::default()]),
            None,
            Some(&psd),
            Some(timestamp),
        )
        .expect("xdg per-psd write");
    let expected =
        psd_shared::taxonomy_xdg_paths_vo::XDGPaths::psd_output_dir("hoodie", Some(timestamp))
            .join("manifest")
            .join("camera-manifest.json");
    assert_eq!(written.value, expected.to_string_lossy().into_owned());
    assert!(expected.exists());
    // Only remove the exact file we created (not the parent directory)
    std::fs::remove_file(&expected).ok();
}

#[test]
fn unit_manifest_writer_xdg_manifest_dir_layout() {
    // Exercises `XDGPaths::manifest_dir`: timestamped name in the shared dir.
    // Use a pid-derived timestamp to avoid collision with concurrent processes.
    let timestamp = format!("{}", std::process::id());
    let written = ManifestWriter::new()
        .create_camera_manifest(
            &tiny_manifest(),
            &tiny_camera(vec![CameraTransformKeyframe::default()]),
            None,
            None,
            Some(&timestamp),
        )
        .expect("xdg manifest-dir write");
    let expected = psd_shared::taxonomy_xdg_paths_vo::XDGPaths::manifest_dir()
        .join(format!("camera-manifest-{timestamp}.json"));
    assert_eq!(written.value, expected.to_string_lossy().into_owned());
    assert!(expected.exists());
    std::fs::remove_file(&expected).ok();
}

#[test]
fn unit_brush_manifest_write_missing_build_is_noop() {
    // The writer serialises the pre-built payload owned by the brush path
    // capability; a manifest without `brush_manifest_build` has nothing to
    // write — `Ok(None)`, no file, no error.
    let manifest = AnimatorManifestVO::new(6, 30.0, 0.2, std::collections::HashMap::new());
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("out.json");
    let written = ManifestWriter::new()
        .create_brush_manifest(
            &manifest,
            None,
            Some(&FilePath::from(out.clone())),
            None,
            None,
        )
        .expect("missing brush build is not an error");
    assert!(written.is_none(), "nothing to write: {written:?}");
    assert!(!dir.path().join("brush-manifest-out.json").exists());
}

#[test]
fn unit_drag_manifest_write_missing_build_is_noop() {
    // The writer serialises the pre-built payload owned by the drag path
    // capability; a manifest without `drag_manifest_build` has nothing to
    // write — `Ok(None)`, no file, no error.
    let manifest = AnimatorManifestVO::new(6, 30.0, 0.2, std::collections::HashMap::new());
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("out.json");
    let written = ManifestWriter::new()
        .create_drag_manifest(
            &manifest,
            None,
            Some(&FilePath::from(out.clone())),
            None,
            None,
        )
        .expect("missing drag build is not an error");
    assert!(written.is_none(), "nothing to write: {written:?}");
    assert!(!dir.path().join("drag-manifest-out.json").exists());
}

#[test]
fn unit_brush_and_drag_manifest_write_prebuilt_entries() {
    // End-to-end write path: the capability-built entries land in the
    // standalone JSON documents under their root keys.
    let dir = tempfile::tempdir().expect("tempdir");
    let brush_entry = SimpleLayerVO {
        brush_stroke: None,
        name: "Layer 1".to_owned(),
        layer_id: "l1".to_owned(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::Brush,
        direction: None,
        keyframes: Vec::new(),
    };
    let drag_entry = SimpleLayerVO {
        brush_stroke: None,
        name: "Layer 2".to_owned(),
        layer_id: "l2".to_owned(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::Drag,
        direction: Some("left".to_owned()),
        keyframes: Vec::new(),
    };
    let manifest = AnimatorManifestVO::new(6, 30.0, 0.2, std::collections::HashMap::new());
    let brush_build = BrushManifestBuildVO {
        entries: vec![brush_entry],
    };
    let drag_build = DragManifestBuildVO {
        entries: vec![drag_entry],
    };
    let out = dir.path().join("out.json");
    let brush_path = ManifestWriter::new()
        .create_brush_manifest(
            &manifest,
            Some(&brush_build),
            Some(&FilePath::from(out.clone())),
            None,
            None,
        )
        .expect("brush write")
        .expect("brush sidecar written");
    let drag_path = ManifestWriter::new()
        .create_drag_manifest(
            &manifest,
            Some(&drag_build),
            Some(&FilePath::from(out)),
            None,
            None,
        )
        .expect("drag write")
        .expect("drag sidecar written");
    let brush_json: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&brush_path.value).expect("brush file"))
            .expect("brush json");
    let brush_layers = brush_json["brush_layers"]
        .as_object()
        .expect("brush_layers");
    // SA-S2-001: sidecars are keyed by canonical layer_id, name stays inside.
    assert!(brush_layers.contains_key("l1"));
    assert_eq!(brush_layers["l1"]["name"], "Layer 1");
    let drag_json: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&drag_path.value).expect("drag file"))
            .expect("drag json");
    let drag_layers = drag_json["drag_layers"].as_object().expect("drag_layers");
    assert!(drag_layers.contains_key("l2"));
    assert_eq!(drag_layers["l2"]["name"], "Layer 2");
}

/// SA-S2-001: two identically named animated layers must yield two distinct
/// sidecar entries (keyed by layer_id), never a last-duplicate-wins collapse.
#[test]
fn unit_duplicate_layer_names_produce_distinct_sidecar_entries() {
    let dir = tempfile::tempdir().expect("tempdir");
    let entry = |id: &str| SimpleLayerVO {
        brush_stroke: None,
        name: "Ink".to_owned(),
        layer_id: id.to_owned(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::Brush,
        direction: None,
        keyframes: Vec::new(),
    };
    let manifest = AnimatorManifestVO::new(6, 30.0, 0.2, std::collections::HashMap::new());
    let brush_build = BrushManifestBuildVO {
        entries: vec![entry("ink-1"), entry("ink-2")],
    };
    let out = dir.path().join("out.json");
    let brush_path = ManifestWriter::new()
        .create_brush_manifest(
            &manifest,
            Some(&brush_build),
            Some(&FilePath::from(out)),
            None,
            None,
        )
        .expect("brush write")
        .expect("brush sidecar written");
    let brush_json: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&brush_path.value).expect("brush file"))
            .expect("brush json");
    let brush_layers = brush_json["brush_layers"]
        .as_object()
        .expect("brush_layers");
    assert_eq!(
        brush_layers.len(),
        2,
        "both duplicates must survive: {brush_layers:?}"
    );
    assert_eq!(brush_layers["ink-1"]["name"], "Ink");
    assert_eq!(brush_layers["ink-2"]["name"], "Ink");
    assert_eq!(brush_layers["ink-1"]["layer_id"], "ink-1");
    assert_eq!(brush_layers["ink-2"]["layer_id"], "ink-2");
}

#[test]
fn unit_manifest_reader_not_found() {
    let dir = tempfile::tempdir().expect("tempdir");
    let missing = dir.path().join("nope.json");
    let err = ManifestWriter::new()
        .read_scripting_manifest(FilePath::from(missing))
        .expect_err("missing must fail");
    let message = err.to_string();
    assert!(
        message.contains("not found"),
        "missing not-found copy: {message}"
    );
}

#[test]
fn unit_manifest_reader_invalid_json_and_non_object_root() {
    let dir = tempfile::tempdir().expect("tempdir");
    let invalid = write_and_expect_error(dir.path(), "invalid.json", "{not-json");
    assert!(invalid.contains("not valid JSON"), "{invalid}");

    let non_object = write_and_expect_error(dir.path(), "array.json", "[1, 2, 3]");
    assert!(non_object.contains("root is not an object"), "{non_object}");
}

#[test]
fn unit_manifest_reader_missing_and_wrong_typed_document_fields() {
    let dir = tempfile::tempdir().expect("tempdir");
    let cases: Vec<(&str, &str, &str)> = vec![
        (
            "no_total.json",
            r#"{"fps":30.0,"duration_seconds":1.0,"layers":[]}"#,
            "'total_frames'",
        ),
        (
            "str_total.json",
            r#"{"total_frames":"six","fps":30.0,"duration_seconds":1.0,"layers":[]}"#,
            "'total_frames'",
        ),
        (
            "no_fps.json",
            r#"{"total_frames":6,"duration_seconds":1.0,"layers":[]}"#,
            "'fps'",
        ),
        (
            "no_duration.json",
            r#"{"total_frames":6,"fps":30.0,"layers":[]}"#,
            "'duration_seconds'",
        ),
        (
            "bad_psd.json",
            r#"{"total_frames":6,"fps":30.0,"duration_seconds":1.0,"psd_path":123,"layers":[]}"#,
            "psd_path",
        ),
        (
            "no_layers.json",
            r#"{"total_frames":6,"fps":30.0,"duration_seconds":1.0}"#,
            "layers",
        ),
    ];
    for (name, raw, needle) in cases {
        let message = write_and_expect_error(dir.path(), name, raw);
        assert!(
            message.contains(needle),
            "{name} expected '{needle}' in: {message}"
        );
    }
}

#[test]
fn unit_manifest_reader_layer_schema_errors() {
    let dir = tempfile::tempdir().expect("tempdir");
    let base_layer = r#"{"id":"l0","name":"L","bounds":{"x":0,"y":0,"width":10,"height":10},
        "sequence_folder":"l0/","animation_type":"brush","motion":"m",
        "source_direction":"top","visible_range":[0,6],"duration":0.2,"clip_duration":0.0}"#;
    let base_no_tail = &base_layer[..base_layer.len() - 1];
    let wrap = |layer: &str| {
        format!(r#"{{"total_frames":6,"fps":30.0,"duration_seconds":0.2,"layers":[{layer}]}}"#)
    };
    let cases: Vec<(&str, String, &str)> = vec![
        (
            "bad_visible_range_len.json",
            wrap(&base_layer.replace("[0,6]", "[0,6,9]")),
            "visible_range",
        ),
        (
            "bad_visible_range_type.json",
            wrap(&base_layer.replace("\"visible_range\":[0,6]", "\"visible_range\":[0,\"six\"]")),
            "visible_range",
        ),
        (
            "numeric_id.json",
            wrap(&base_layer.replace("\"id\":\"l0\"", "\"id\":123")),
            "'id'",
        ),
        (
            "bool_width.json",
            wrap(&base_layer.replace("\"width\":10", "\"width\":true")),
            "'width'",
        ),
        (
            "numeric_blend.json",
            wrap(&format!(r#"{base_no_tail},"blend_mode":5}}"#)),
            "blend_mode",
        ),
        (
            "numeric_mask.json",
            wrap(&format!(r#"{base_no_tail},"mask_texture_path":5}}"#)),
            "mask_texture_path",
        ),
    ];
    for (name, raw, needle) in cases {
        let message = write_and_expect_error(dir.path(), name, &raw);
        assert!(
            message.contains(needle),
            "{name} expected '{needle}' in: {message}"
        );
    }
}

#[test]
fn scripting_manifest_legacy_defaults_and_roundtrip() {
    let dir = tempfile::tempdir().expect("tempdir");
    let path = dir.path().join("legacy.json");
    let layer = serde_json::json!({
        "id":"l0", "name":"Layer", "bounds":{"x":-2,"y":3,"width":10,"height":8},
        "sequence_folder":"l0/", "animation_type":"brush", "motion":"m",
        "source_direction":"top", "visible_range":[0,6], "duration":0.2,
        "clip_duration":0.0, "visible":null, "blend_mode":null
    });
    let manifest = serde_json::json!({"total_frames":6,"fps":30,"duration_seconds":0.2,
        "layers":[layer]});
    std::fs::write(&path, manifest.to_string()).expect("write");
    let parsed = ManifestWriter::new()
        .read_scripting_manifest(FilePath::from(path))
        .expect("parse");
    assert!(parsed.layers[0].visible);
    assert_eq!(parsed.layers[0].blend_mode, "normal");
    assert_eq!(parsed.layers[0].bounds.x, -2.0);
    assert_eq!(
        psd_scripting::ScriptingManifest::from_json(&parsed.to_json().unwrap()).unwrap(),
        parsed
    );
}

#[test]
fn camera_manifest_preserves_fractional_positions_and_fallbacks() {
    use psd_animator::taxonomy_animator_vo::CameraManifestVO;
    use psd_shared::Vector3;
    let dir = tempfile::tempdir().unwrap();
    let key = CameraTransformKeyframe {
        camera_position: Vector3::new(0.1, -0.2, 0.3),
        ..Default::default()
    };
    let manifest = tiny_manifest();
    let camera = tiny_camera(vec![key]);
    let path = ManifestWriter::new()
        .create_camera_manifest(
            &manifest,
            &camera,
            Some(&FilePath::from(dir.path().join("out.json"))),
            None,
            None,
        )
        .unwrap();
    let content = std::fs::read_to_string(path.value).unwrap();
    let value: serde_json::Value = serde_json::from_str(&content).unwrap();
    assert_eq!(
        value["camera_keyframes"][0]["position"],
        serde_json::json!({"x":0.1_f32,"y":-0.2_f32,"z":-0.3_f32})
    );
    assert!(serde_json::from_str::<CameraManifestVO>("[]").is_err());
    let typed: CameraManifestVO = serde_json::from_str(r#"{"camera_keyframes":[{"frame":"bad","position":{"x":1,"y":"bad"}}, {"position":null}, {}], "three_d_layers":["ok",42]}"#).unwrap();
    let keys = typed.camera_keyframes.unwrap();
    assert_eq!(keys[0].frame, 0);
    assert_eq!(keys[0].position.unwrap().y, 0.0);
    assert_eq!(keys[1].position.unwrap().x, 0.0);
    assert!(keys[2].position.is_none());
    assert_eq!(typed.three_d_layers.unwrap(), ["ok"]);
}
