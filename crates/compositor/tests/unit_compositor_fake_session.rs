//! Unit tests for the `EffectcraftSession` Fake transport (PR4).
//!
//! Exercises the plan `d77e51ff` §2 fake behaviour: `with_fake_transport()`
//! → `comp.new` → `file.import` → `prop.addKey` → `batch` → `info` →
//! `save` into a temp file → read the file back. No `effectcraft-cli`
//! required.

use psd_compositor::capabilities_compositor_effectcraft_session::{
    EffectcraftSession, EffectcraftTransport,
};
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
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

#[test]
fn fake_exec_initialises_project_and_records_keyframes() {
    let mut session = fake_session();

    session.exec("comp.new", json!({"name": "main"})).unwrap();
    let import = session
        .exec("file.import", json!({"source": "psd.psd"}))
        .unwrap();
    let import_id = import.get("id").and_then(Value::as_str).expect("import id");
    assert_eq!(import_id, "import-0");

    session
        .exec(
            "prop.addKey",
            json!({"layer": 1, "frame": 10, "value": 42.0}),
        )
        .unwrap();
    // Unrecognised commands no-op to an empty object.
    let unknown = session.exec("layer.newShape", json!({"w": 1})).unwrap();
    assert_eq!(unknown, json!({}));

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
            .any(|item| item.get("id") == Some(&json!(import_id)))
    );
    let keyframes = info
        .get("keyframes")
        .and_then(Value::as_array)
        .expect("keyframes recorded");
    assert_eq!(keyframes.len(), 1);
    assert_eq!(keyframes[0].get("layer"), Some(&json!(1)));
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
    assert_eq!(results[2], json!({}));
    let info = session.info().unwrap();
    assert_eq!(
        info.get("comp").and_then(|comp| comp.get("name")),
        Some(&json!("batch"))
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
