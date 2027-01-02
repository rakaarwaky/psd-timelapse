//! In-memory EffectCraft simulation for the explicitly selected fake transport.

use std::collections::HashMap;

use serde_json::{Value, json};

use crate::taxonomy_compositor_error::CompositorDomainError;

/// Fake dispatch: mutate `state` and return the step result.
/// Stub shapes mirror the engine responses the persistent
/// preparation drive loop reads. A response carrying an `error` key
/// is mapped to `Err` by this dispatcher, so the fake
/// can exercise production failure branches (e.g. the best-effort
/// rename path in `import_overlay_asset`).
pub(crate) fn fake_exec(
    state: &mut HashMap<String, Value>,
    command: &str,
    params: Value,
) -> Result<Value, CompositorDomainError> {
    // Record every dispatched command name in call order so tests can assert
    // ordering invariants across the individually-recorded state lists.
    push_list_entry(state, "command_order", json!(command));
    let result: Value = match command {
        "comp.new" => {
            state.insert(
                "comp".to_string(),
                json!({
                    "name": params.get("name").cloned().unwrap_or_else(|| Value::String("comp".to_string())),
                    "layers": []
                }),
            );
            json!({"ok": true})
        }
        "comp.setSwitch" => {
            push_list_entry(state, "comp_switch_calls", params);
            json!({"ok": true})
        }
        // PSD-layer import: one composition plus one item id, so the
        // drive loop can resolve comp ids, layer names, and item ids.
        "file.import" => {
            // Synthetic item ID, deterministic per import call.
            let next = state
                .get("next_item_id")
                .and_then(Value::as_u64)
                .unwrap_or(1);
            let names: Vec<String> = if params.get("importAs").and_then(Value::as_str)
                == Some("compositionLayerSizes")
            {
                state
                    .get("manifest_layer_names")
                    .and_then(Value::as_array)
                    .map(|values| {
                        values
                            .iter()
                            .filter_map(Value::as_str)
                            .map(str::to_owned)
                            .collect()
                    })
                    .filter(|names: &Vec<String>| !names.is_empty())
                    .unwrap_or_else(|| vec!["Layer 1".to_owned()])
            } else {
                vec!["Layer 1".to_owned()]
            };
            let items: Vec<u64> = (next..next + names.len() as u64).collect();
            state.insert("next_item_id".to_owned(), json!(next + names.len() as u64));
            push_list_entry(
                state,
                "imported",
                json!({
                    "id": format!("import-{next}"),
                    "source": params.get("source").cloned().unwrap_or(Value::Null)
                }),
            );
            let layers: Vec<Value> = names
                .iter()
                .zip(&items)
                .map(|(name, id)| json!({"name": name, "id": id, "type": "Solid"}))
                .collect();
            state.insert(
                "activeComp".to_string(),
                json!({
                    "id": next, "name": "PSD import comp", "layers": layers
                }),
            );
            let project = state
                .entry("project".to_string())
                .or_insert_with(|| json!({"items": []}));
            if let Value::Object(map) = project {
                let entries = map
                    .entry("items".to_string())
                    .or_insert_with(|| Value::Array(Vec::new()));
                if let Value::Array(entries) = entries {
                    entries.extend(items.iter().map(|id| json!({"id": id, "type": "Solid"})));
                }
            }
            json!({"id": next, "comps": [next], "items": items})
        }
        "prop.addKey" => {
            let layer = params.get("layer").cloned().unwrap_or(Value::Null);
            let frame = params.get("frame").cloned().unwrap_or(Value::Null);
            let time = params.get("time").cloned().unwrap_or(Value::Null);
            let path = params.get("path").cloned().unwrap_or(Value::Null);
            let value = params.get("value").cloned().unwrap_or(Value::Null);
            push_list_entry(
                state,
                "keyframes",
                json!({"layer": layer, "frame": frame, "time": time, "path": path, "value": value}),
            );
            json!({"ok": true})
        }
        "prop.toggleAnimation" => json!({"ok": true}),
        "layer.newShape" => {
            // First shape id is always 100 (base + 0).
            let next = state
                .get("shapes")
                .and_then(|v| v.as_array().map(|a| a.len()))
                .unwrap_or(0);
            let shape_id = next as u64 + 100;
            push_list_entry(
                state,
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
                push_list_entry(
                    state,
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
            push_list_entry(state, "track_mattes", params);
            json!({"ok": true})
        }
        // Mask-reveal Gaussian Blur setup: `effect.apply` on the shape layer
        // returns a `paths` array (the engine's real response shape); the
        // fake records the call and returns a stable non-empty paths array
        // so the production code's `paths[0]` read works.
        "effect.apply" => {
            // Test-only escape hatch: arm_fake_effect_apply_failure fails
            // the next effect.apply call once so the production
            // `apply_mask_reveal_with` error branch (abort before matte)
            // can be exercised. Mirrors the `arm_fake_rename_failure` pattern.
            let armed = state
                .get("fake_effect_apply_fail_armed")
                .and_then(Value::as_bool)
                .unwrap_or(false);
            if armed {
                state.remove("fake_effect_apply_fail_armed");
                state.insert("last_effect_apply_failed".to_string(), json!(true));
                json!({
                    "error": "fake effect.apply failure (armed via arm_fake_effect_apply_failure)"
                })
            } else {
                let layers = params
                    .get("layers")
                    .and_then(Value::as_array)
                    .cloned()
                    .unwrap_or_default();
                let effect = params.get("effect").cloned().unwrap_or(Value::Null);
                // Mirror the real engine response shape: the effect name
                // (`effect`), the effect ids (`effects`), and the resulting
                // property paths (`paths`).
                let next_effect = state
                    .get("effect_calls")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0)
                    + 1;
                let path = format!("effects/#{next_effect}");
                push_list_entry(
                    state,
                    "effect_calls",
                    json!({
                        "layers": layers,
                        "effect": effect,
                        "paths": [path],
                    }),
                );
                json!({
                    "effect": effect,
                    "effects": [next_effect],
                    "paths": [path],
                })
            }
        }
        // `prop.set` records layer/path/value under `prop_sets` for
        // regression visibility.
        "prop.set" => {
            let layer = params.get("layer").cloned().unwrap_or(Value::Null);
            let path = params.get("path").cloned().unwrap_or(Value::Null);
            let value = params.get("value").cloned().unwrap_or(Value::Null);
            push_list_entry(
                state,
                "prop_sets",
                json!({"layer": layer, "path": path, "value": value}),
            );
            json!({"ok": true})
        }
        "layer.addItem" => {
            let next = state
                .get("added_layers")
                .and_then(|v| v.as_array().map(|a| a.len()))
                .unwrap_or(0);
            let layer_id = next as u64 + 1;
            push_list_entry(
                state,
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
            let next = state
                .get("cameras")
                .and_then(|v| v.as_array().map(|a| a.len()))
                .unwrap_or(0);
            let camera_id = next as u64 + 1;
            push_list_entry(
                state,
                "cameras",
                json!({
                    "id": camera_id,
                    "name": params.get("name").cloned().unwrap_or(Value::Null),
                }),
            );
            json!({"result": {"id": camera_id}})
        }
        // Mirrors the `layer.newCamera` shape for null layer ids.
        "layer.newNull" => {
            let next = state
                .get("nulls")
                .and_then(|v| v.as_array().map(|a| a.len()))
                .unwrap_or(0);
            let null_id = next as u64 + 1;
            push_list_entry(
                state,
                "nulls",
                json!({
                    "id": null_id,
                    "name": params.get("name").cloned().unwrap_or(Value::Null),
                }),
            );
            json!({"result": {"id": null_id}})
        }
        // Parent & link: attach the listed layers to the given parent
        // layer. Records the link for regression visibility.
        "layer.setParent" => {
            let layers = params
                .get("layers")
                .and_then(Value::as_array)
                .cloned()
                .unwrap_or_default();
            let parent = params.get("parent").cloned().unwrap_or(Value::Null);
            push_list_entry(
                state,
                "parent_links",
                json!({"layers": layers, "parent": parent}),
            );
            json!({"ok": true})
        }
        "layer.rename" => {
            // Test-only escape hatch: when `arm_fake_rename_failure` has
            // armed this call to fail once, so the production
            // best-effort rename branch (warn + continue) can be exercised.
            // The dispatcher maps the `error` key to `Err` on the protocol
            // path; the armed flag is consumed here (fail-once).
            let armed = state
                .get("fake_rename_fail_armed")
                .and_then(Value::as_bool)
                .unwrap_or(false);
            if armed {
                state.remove("fake_rename_fail_armed");
                state.insert("last_rename_failed".to_string(), json!(true));
                json!({
                    "error": "fake layer.rename failure (armed via arm_fake_rename_failure)"
                })
            } else {
                json!({
                    "ok": true,
                    "layer": params.get("layer").cloned().unwrap_or(Value::Null),
                    "name": params.get("name").cloned().unwrap_or(Value::Null),
                })
            }
        }
        // Accepts both `layers` (documented) and legacy singular `layer`; records shape for regression visibility
        "layer.setSwitch" => {
            // Recorded `shape` is one of: `"layers"` (plural),
            // `"layer"` (legacy singular), or `"missing"` (neither
            // target present — also covers a wrong param name).
            let shape = if params
                .get("layers")
                .and_then(Value::as_array)
                .is_some_and(|a| !a.is_empty() && a.iter().all(Value::is_number))
            {
                "layers"
            } else if params.get("layer").is_some() {
                "layer"
            } else {
                "missing"
            };
            let layer = params.get("layer").cloned().unwrap_or(Value::Null);
            let layers = params.get("layers").cloned().unwrap_or(Value::Null);
            let switch = params.get("switch").cloned().unwrap_or(Value::Null);
            let value = params.get("value").cloned().unwrap_or(Value::Null);
            // Test-only: armed via `arm_fake_set_switch_failure` — fails only the
            // switch named in `fake_set_switch_fail_target` so threeD still succeeds.
            let armed = state
                .get("fake_set_switch_fail_armed")
                .and_then(Value::as_bool)
                .unwrap_or(false);
            let target = state
                .get("fake_set_switch_fail_target")
                .cloned()
                .unwrap_or(Value::Null);
            if armed && switch == target {
                // Record the failed call so the test can assert which switch failed.
                push_list_entry(
                    state,
                    "switch_calls",
                    json!({
                        "shape": shape,
                        "layer": layer,
                        "layers": layers,
                        "switch": switch,
                        "value": value,
                        "error": true,
                    }),
                );
                state.remove("fake_set_switch_fail_armed");
                state.remove("fake_set_switch_fail_target");
                state.insert("last_set_switch_failed".to_string(), switch.clone());
                json!({
                    "error": format!(
                        "fake layer.setSwitch failure for switch {switch} \
                         (armed via arm_fake_set_switch_failure)"
                    )
                })
            } else {
                // Non-matching switch (or un-armed): fall through to the success path.
                push_list_entry(
                    state,
                    "switch_calls",
                    json!({
                        "shape": shape,
                        "layer": layer,
                        "layers": layers,
                        "switch": switch,
                        "value": value,
                    }),
                );
                if shape == "missing" {
                    // Test-diagnostic only: this warn emits only if the host
                    // installs a `tracing` subscriber; the recorded `missing`
                    // shape in state is the asserted regression marker.
                    tracing::warn!(
                        "layer.setSwitch received neither `layers` nor `layer` param; switch {switch} not applied"
                    );
                }
                json!({
                    "ok": true,
                    "shape": shape,
                    "switch": switch,
                    "value": value,
                })
            }
        }
        "layer.timing" => {
            push_list_entry(state, "timings", params);
            json!({"ok": true})
        }
        "layer.setBlendMode" => {
            push_list_entry(state, "blend_calls", params);
            json!({"ok": true})
        }
        "comp.open" => {
            json!({"ok": true})
        }
        _ => json!({}),
    };
    match result.get("error") {
        Some(msg) => Err(CompositorDomainError::Validation(msg.to_string())),
        None => Ok(result),
    }
}

/// Append `item` to the `key` list, creating the list if absent.
fn push_list_entry(state: &mut HashMap<String, Value>, key: &str, item: Value) {
    let list = state
        .entry(key.to_string())
        .or_insert_with(|| Value::Array(Vec::new()));
    if let Value::Array(items) = list {
        items.push(item);
    }
}
