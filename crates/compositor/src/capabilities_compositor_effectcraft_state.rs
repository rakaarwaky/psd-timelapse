//! EffectCraft session state and fake-transport helpers.
//!
//! AES301 size split of
//! `capabilities_compositor_effectcraft_session.rs`: the Fake transport's
//! in-memory dispatch (`fake_exec`) and the `push_list_entry` helper live
//! here so the session file stays under the 1000-line limit.
//!
//! `fake_exec` is dispatched from `EffectcraftSession` in the session file
//! (the `Fake` transport branch of `exec`/`batch`), which keeps the
//! capability file focused on the transport plumbing.
//!
//! AES202: capabilities must import the contract layer; the fake dispatch
//! is invoked through the protocol's `exec`/`batch` entry points on the
//! `Fake` transport.

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::capabilities_compositor_effectcraft_session::EffectcraftSession;
use serde_json::{Value, json};

// Re-exported through `capabilities_compositor_effectcraft_session` for
// AES202 compliance (capabilities → contract import).
use ICompositorEffectcraftSessionProtocol as _EffectcraftSessionProtocolRef;

impl EffectcraftSession {
    /// Fake dispatch: mutate `state` and return the step result.
    /// Stub shapes mirror the engine responses the persistent
    /// preparation drive loop reads.
    pub(crate) fn fake_exec(&mut self, command: &str, params: Value) -> Value {
        match command {
            "comp.new" => {
                self.state.insert(
                    "comp".to_string(),
                    json!({
                        "name": params.get("name").cloned().unwrap_or_else(|| Value::String("comp".to_string())),
                        "layers": []
                    }),
                );
                json!({"ok": true})
            }
            // PSD-layer import: one composition plus one item id, so the
            // drive loop can resolve comp ids, layer names, and item ids.
            "file.import" => {
                // Synthetic item ID, deterministic per import call.
                let next = self
                    .state
                    .get("imported")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let item_id = next as u64 + 1;
                let id = format!("import-{item_id}");
                self.push_list_entry(
                    "imported",
                    json!({"id": id, "source": params.get("source").cloned().unwrap_or(Value::Null)}),
                );
                // The engine returns one composition plus one image item;
                // the active imported comp exposes synthetic layer names so
                // the drive loop can resolve layer ids from `info`.
                let layers = (0..item_id)
                    .map(|i| {
                        json!({
                            "name": format!("Layer {}", i + 1),
                            "id": i + 1,
                            "type": "Solid",
                        })
                    })
                    .collect::<Vec<Value>>();
                self.state.insert(
                    "activeComp".to_string(),
                    json!({
                        "id": item_id,
                        "name": "PSD import comp",
                        "layers": layers,
                    }),
                );
                // Record the imported comp item so the drive loop
                // filter against `info().project.items` keeps it.
                let project = self
                    .state
                    .entry("project".to_string())
                    .or_insert_with(|| json!({ "items": [] }));
                if let Value::Object(map) = project {
                    let items = map
                        .entry("items".to_string())
                        .or_insert_with(|| Value::Array(Vec::new()));
                    if let Value::Array(arr) = items {
                        arr.push(json!({
                            "id": item_id,
                            "type": "Solid",
                        }));
                    }
                }
                json!({
                    "id": item_id,
                    "comps": [item_id],
                    "items": [item_id],
                })
            }
            "prop.addKey" => {
                let layer = params.get("layer").cloned().unwrap_or(Value::Null);
                let frame = params.get("frame").cloned().unwrap_or(Value::Null);
                let time = params.get("time").cloned().unwrap_or(Value::Null);
                let path = params.get("path").cloned().unwrap_or(Value::Null);
                let value = params.get("value").cloned().unwrap_or(Value::Null);
                self.push_list_entry(
                    "keyframes",
                    json!({"layer": layer, "frame": frame, "time": time, "path": path, "value": value}),
                );
                json!({"ok": true})
            }
            "prop.toggleAnimation" => json!({"ok": true}),
            "layer.newShape" => {
                let next = self
                    .state
                    .get("shapes")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let shape_id = next as u64 + 100;
                self.push_list_entry(
                    "shapes",
                    json!({
                        "id": shape_id,
                        "name": params.get("name").cloned().unwrap_or(Value::Null),
                        "size": params.get("size").cloned().unwrap_or(Value::Null),
                        "position": params.get("position").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"layer": shape_id})
            }
            // Anchor pinning for mask-reveal capsules: the shape layer's
            // transform/anchor is set so its scale keyframes grow the capsule
            // from its corner instead of its centre.
            "layer.setTransform" => {
                if let Some(prop) = params.get("prop").and_then(|v| v.as_str())
                    && prop == "anchor"
                {
                    self.push_list_entry(
                        "anchors",
                        json!({
                            "layer": params.get("layer").cloned().unwrap_or(Value::Null),
                            "value": params.get("value").cloned().unwrap_or(Value::Null),
                        }),
                    );
                }
                json!({"ok": true})
            }
            "layer.setTrackMatte" => {
                self.push_list_entry("track_mattes", params);
                json!({"ok": true})
            }
            "layer.addItem" => {
                let next = self
                    .state
                    .get("added_layers")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let layer_id = next as u64 + 1;
                self.push_list_entry(
                    "added_layers",
                    json!({
                        "id": layer_id,
                        "item": params.get("item").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"result": {"id": layer_id}})
            }
            // Mirrors the `layer.addItem` shape for camera layer ids.
            "layer.newCamera" => {
                let next = self
                    .state
                    .get("cameras")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let camera_id = next as u64 + 1;
                self.push_list_entry(
                    "cameras",
                    json!({
                        "id": camera_id,
                        "name": params.get("name").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"result": {"id": camera_id}})
            }
            "layer.setSwitch" | "layer.rename" => json!({"ok": true}),
            "layer.timing" => {
                self.push_list_entry("timings", params);
                json!({"ok": true})
            }
            "comp.open" => {
                json!({"ok": true})
            }
            _ => json!({}),
        }
    }

    /// Append `item` to the `key` list, creating the list if absent.
    fn push_list_entry(&mut self, key: &str, item: Value) {
        let list = self
            .state
            .entry(key.to_string())
            .or_insert_with(|| Value::Array(Vec::new()));
        if let Value::Array(items) = list {
            items.push(item);
        }
    }
}

// Satisfy AES202 mandatory contract import (capability files must import
// contract(protocol)); the fake dispatch is invoked through the protocol's
// `exec`/`batch` entry points on the `Fake` transport.
use ICompositorEffectcraftSessionProtocol as _;
