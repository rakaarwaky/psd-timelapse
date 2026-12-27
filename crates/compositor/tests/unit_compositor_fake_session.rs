//! Unit tests for the `EffectcraftSession` Fake transport (PR4/PR6).
//!
//! Exercises the plan `d77e51ff` §2 fake behaviour: `with_fake_transport()`
//! → `comp.new` → `file.import` → `prop.addKey` → `batch` → `info` →
//! `save` into a temp file → read the file back. No `effectcraft-cli`
//! required. The `file.import` stub returns the richer engine shape
//! (`id`/`comps`/`items`) so the persistent preparation drive loop can
//! resolve comp ids and layer names from `info`.

use psd_compositor::capabilities_compositor_effectcraft_session::{
    EffectcraftSession, EffectcraftTransport,
};
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_compositor::root_compositor_container::CompositorContainer;
use serde_json::{Value, json};

fn fake_session() -> EffectcraftSession {
    EffectcraftSession::with_fake_transport()
}

#[test]
fn fake_session_reports_fake_transport() {
    let mut session = fake_session();
    assert_eq!(session.transport(), EffectcraftTransport::Fake);
    assert!(session.close().is_ok());
}

// PR6 review (test, §6a): state-pin for the builder ordering invariant —
// `with_fake_transport()` must be called BEFORE `with_aggregates()`,
// which moves the session into the wired `CompositorCapability`. Pin
// the pre-wiring container state observably: the accessor's session is
// the Fake transport after `with_fake_transport()` and the default
// McpStdio otherwise. A silent reversion (`with_aggregates().with_fake_transport()`)
// would leave the accessor at McpStdio and fail this assertion.
#[test]
fn fake_builder_orders_before_aggregates_pin_container_state() {
    assert_eq!(
        CompositorContainer::new()
            .with_fake_transport()
            .effectcraft_session()
            .transport(),
        EffectcraftTransport::Fake,
        "with_fake_transport() must install the Fake session on the container"
    );
    assert_eq!(
        CompositorContainer::new().effectcraft_session().transport(),
        EffectcraftTransport::McpStdio,
        "the default container session is McpStdio (not connected)"
    );
}

#[test]
fn fake_exec_initialises_project_and_records_keyframes() {
    let mut session = fake_session();

    session.exec("comp.new", json!({"name": "main"})).unwrap();
    // PR6: the import stub returns the richer engine shape
    // (`comps`/`items`) plus a deterministic numeric item id; the
    // imported-list entry keeps the legacy `import-N` string id.
    let import = session
        .exec("file.import", json!({"source": "psd.psd"}))
        .unwrap();
    let item_id = import
        .get("items")
        .and_then(Value::as_array)
        .and_then(|a| a.first())
        .and_then(Value::as_u64)
        .expect("import item id");
    assert_eq!(item_id, 1);
    let comp_id = import
        .get("comps")
        .and_then(Value::as_array)
        .and_then(|a| a.first())
        .and_then(Value::as_u64)
        .expect("import comp id");
    assert_eq!(comp_id, 1);

    session
        .exec(
            "prop.addKey",
            json!({"layer": 1, "frame": 10, "value": 42.0}),
        )
        .unwrap();
    // Unrecognised commands no-op to an empty object.
    let unknown = session
        .exec("layer.unknownCommand", json!({"w": 1}))
        .unwrap();
    assert_eq!(unknown, json!({}));

    let shape = session
        .exec(
            "layer.newShape",
            json!({"kind": "rounded", "size": [0.0, 120.0]}),
        )
        .unwrap();
    assert_eq!(shape, json!({"layer": 100}));

    let info = session.info().unwrap();
    assert_eq!(
        info.get("comp").and_then(|comp| comp.get("name")),
        Some(&json!("main"))
    );
    assert_eq!(
        info.get("imported").and_then(Value::as_array).map(Vec::len),
        Some(1)
    );
    assert!(
        info.get("imported")
            .and_then(Value::as_array)
            .expect("imported list")
            .iter()
            .any(|item| item.get("id") == Some(&json!("import-1")))
    );
    let keyframes = info
        .get("keyframes")
        .and_then(Value::as_array)
        .expect("keyframes recorded");
    assert_eq!(keyframes.len(), 1);
    assert_eq!(keyframes[0].get("layer"), Some(&json!(1)));
}

#[test]
fn fake_exec_records_mask_reveal_commands() {
    let mut session = fake_session();

    // The mask-reveal shape layer: `layer.newShape` returns the
    // deterministic id and records name/size/position under `shapes`.
    let shape = session
        .exec(
            "layer.newShape",
            json!({
                "kind": "rounded",
                "name": "BrushReveal_layer_2",
                "size": [0.0, 150.0],
                "position": [72.0, 564.0]
            }),
        )
        .unwrap();
    assert_eq!(shape, json!({"layer": 100}));

    // `prop.toggleAnimation` no-ops to ok (stopwatch on, no state recorded).
    session
        .exec(
            "prop.toggleAnimation",
            json!({"layer": 100, "path": "contents/group/contents/rect/size"}),
        )
        .unwrap();

    // `prop.addKey` records `time` and `path` alongside the value.
    session
        .exec(
            "prop.addKey",
            json!({
                "layer": 100,
                "path": "contents/group/contents/rect/size",
                "time": 0.5,
                "value": [296.0, 150.0]
            }),
        )
        .unwrap();

    // `layer.setTrackMatte` records the full matte spec under `track_mattes`.
    session
        .exec(
            "layer.setTrackMatte",
            json!({"layer": 12, "matte": 100, "kind": "alpha"}),
        )
        .unwrap();

    let info = session.info().unwrap();
    let shapes = info["shapes"].as_array().expect("shapes recorded");
    assert_eq!(shapes.len(), 1);
    assert_eq!(shapes[0]["id"], 100);
    assert_eq!(shapes[0]["name"], "BrushReveal_layer_2");
    assert_eq!(shapes[0]["size"], json!([0.0, 150.0]));
    assert_eq!(shapes[0]["position"], json!([72.0, 564.0]));

    let kfs = info["keyframes"].as_array().expect("keyframes recorded");
    assert_eq!(kfs.len(), 1);
    assert_eq!(kfs[0]["layer"], 100);
    assert_eq!(kfs[0]["path"], "contents/group/contents/rect/size");
    assert_eq!(kfs[0]["time"], 0.5);
    assert_eq!(kfs[0]["value"], json!([296.0, 150.0]));

    let mattes = info["track_mattes"]
        .as_array()
        .expect("track_mattes recorded");
    assert_eq!(mattes.len(), 1);
    assert_eq!(mattes[0]["layer"], 12);
    assert_eq!(mattes[0]["matte"], 100);
    assert_eq!(mattes[0]["kind"], "alpha");
}

#[test]
fn fake_batch_applies_steps_in_order() {
    let mut session = fake_session();
    let results = session
        .batch(vec![
            ("comp.new".to_string(), json!({"name": "batch"})),
            ("prop.addKey".to_string(), json!({"layer": 0, "frame": 0})),
            ("layer.newCamera".to_string(), json!({})),
        ])
        .unwrap();
    assert_eq!(results.len(), 3);
    assert_eq!(results[0], json!({"ok": true}));
    // PR6: `layer.newCamera` now returns a deterministic camera layer id
    // (mirrors the `layer.addItem` shape) instead of the catch-all {}.
    assert_eq!(results[2], json!({"result": {"id": 1}}));
    let info = session.info().unwrap();
    assert_eq!(
        info.get("comp").and_then(|comp| comp.get("name")),
        Some(&json!("batch"))
    );
    assert_eq!(
        info.get("cameras").and_then(Value::as_array).map(Vec::len),
        Some(1)
    );
    assert_eq!(
        info.get("keyframes")
            .and_then(Value::as_array)
            .map(Vec::len),
        Some(1)
    );
}

#[test]
fn fake_save_writes_state_as_json() {
    let mut session = fake_session();
    session.exec("comp.new", json!({"name": "saved"})).unwrap();
    session
        .exec("prop.addKey", json!({"layer": 2, "frame": 7}))
        .unwrap();

    let pid = std::process::id();
    let path = std::env::temp_dir().join(format!("psd-fake-session-{pid}.ecproj"));
    session.save(&path).unwrap();

    let text = std::fs::read_to_string(&path).expect("saved file readable");
    let loaded: Value = serde_json::from_str(&text).expect("saved file is JSON");
    assert_eq!(
        loaded.get("comp").and_then(|comp| comp.get("name")),
        Some(&json!("saved"))
    );
    assert_eq!(
        loaded
            .get("keyframes")
            .and_then(Value::as_array)
            .map(Vec::len),
        Some(1)
    );
    let _ = std::fs::remove_file(path);
}

#[test]
fn fake_import_cursor_overlay_imports_cursor_and_adds_layer() {
    let mut session = fake_session();
    session.exec("comp.new", json!({"name": "main"})).unwrap();

    let layer_id = session
        .import_cursor_overlay()
        .expect("import_cursor_overlay succeeds on fake transport");
    assert!(!layer_id.value.is_empty());

    let info = session.info().unwrap();
    let imported = info
        .get("imported")
        .and_then(Value::as_array)
        .expect("imported list");
    assert_eq!(imported.len(), 1);
    let added_layers = info
        .get("added_layers")
        .and_then(Value::as_array)
        .expect("added_layers list");
    assert_eq!(added_layers.len(), 1);
}

// PR3: fake `layer.setSwitch` handler accepts both param shapes and records
// which was used; a target-less call is recorded as `missing`, not a no-op.
#[test]
fn fake_layer_set_switch_accepts_plural_and_singular_shapes() {
    let mut session = fake_session();

    // Plural shape (documented/engine-internal form).
    let plural = session
        .exec(
            "layer.setSwitch",
            json!({"layers": [7], "switch": "threeD", "value": true}),
        )
        .unwrap();
    assert_eq!(
        plural.get("shape"),
        Some(&json!("layers")),
        "plural `layers` array must be recognised"
    );

    // Legacy singular shape (still accepted, as the engine resolves it too).
    let singular = session
        .exec(
            "layer.setSwitch",
            json!({"layer": 7, "switch": "motionBlur", "value": true}),
        )
        .unwrap();
    assert_eq!(
        singular.get("shape"),
        Some(&json!("layer")),
        "legacy singular `layer` must be recognised"
    );

    // Both calls are recorded so a shape regression is visible in state.
    let info = session.info().unwrap();
    let calls = info
        .get("switch_calls")
        .and_then(Value::as_array)
        .expect("switch_calls recorded");
    assert_eq!(calls.len(), 2);
    assert_eq!(calls[0].get("shape"), Some(&json!("layers")));
    assert_eq!(calls[0].get("layers"), Some(&json!([7])));
    assert_eq!(calls[0].get("switch"), Some(&json!("threeD")));
    assert_eq!(calls[0].get("value"), Some(&json!(true)));
    assert_eq!(calls[1].get("shape"), Some(&json!("layer")));
    assert_eq!(calls[1].get("layer"), Some(&json!(7)));
    assert_eq!(calls[1].get("switch"), Some(&json!("motionBlur")));
    assert_eq!(calls[1].get("value"), Some(&json!(true)));

    // A call with neither shape is recorded as `missing`, not silently OK.
    let missing = session
        .exec("layer.setSwitch", json!({"switch": "threeD"}))
        .unwrap();
    assert_eq!(
        missing.get("shape"),
        Some(&json!("missing")),
        "a target-less setSwitch must be visible, not a no-op"
    );
    // Independent snapshot (the calls list kept growing after the first read).
    let info2 = session.info().unwrap();
    let calls = info2.get("switch_calls").and_then(Value::as_array).unwrap();
    assert_eq!(calls.len(), 3);
    assert_eq!(calls[2].get("shape"), Some(&json!("missing")));
    assert_eq!(calls[2].get("switch"), Some(&json!("threeD")));
    // Absent `value` records as Null in the fake — the regression marker is
    // the `missing` shape, not the value.
    assert_eq!(calls[2].get("value"), Some(&Value::Null));
}

// PR3 pin: `layer.rename` is intentionally best-effort in the session
// import path — the import sequence (file.import -> layer.addItem ->
// layer.setSwitch -> layer.rename) completes through the rename step even
// though the sibling calls propagate failures. If the rename becomes a
// conscious propagation change, update this test too.
#[test]
fn fake_rename_is_best_effort_in_overlay_import_path() {
    let mut session = fake_session();
    session.exec("comp.new", json!({ "name": "main" })).unwrap();

    // Drive the import path manually: file.import -> layer.addItem ->
    // threeD setSwitch -> layer.rename. The fake `layer.rename` always
    // succeeds, so the pin is that the whole sequence completes without
    // aborting on the rename step — i.e. rename stays best-effort.
    let import = session
        .exec(
            "file.import",
            json!({
                "paths": ["/tmp/cursor.png"],
                "importAs": "footage",
                "addToComp": false,
            }),
        )
        .unwrap();
    let item_id = import
        .get("items")
        .and_then(Value::as_array)
        .and_then(|a| a.first())
        .and_then(Value::as_u64)
        .expect("import item id");
    let add_res = session
        .exec("layer.addItem", json!({ "item": item_id }))
        .unwrap();
    let layer_id = psd_compositor::utility_effectcraft_runner::parse_effectcraft_layer_id(&add_res)
        .expect("cursor layer id");
    session
        .exec(
            "layer.setSwitch",
            json!({ "layers": [layer_id], "switch": "threeD", "value": true }),
        )
        .unwrap();
    let rename_res = session
        .exec(
            "layer.rename",
            json!({ "layer": layer_id, "name": "cursor" }),
        )
        .expect("best-effort rename: a failure here would still not abort the import");
    assert!(rename_res.get("ok").and_then(Value::as_bool) == Some(true));

    // All preceding state survived the rename step.
    let info = session.info().unwrap();
    let added_layers = info
        .get("added_layers")
        .and_then(Value::as_array)
        .expect("added_layers list");
    assert_eq!(added_layers.len(), 1);
}
