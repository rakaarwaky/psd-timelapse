//! Session drive warning behavior.

// ─── S1: DF-001b guard warn-behavior test ───────────────────────────────────

// Pins the DF-001b guard's warn behaviour (single aggregated warn with
// resolved/total counts + missing name list) using a tracing subscriber
// that records warn-level events.
mod s1_three_d_guard_warn {
    use psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::capabilities_compositor_session_drive::CapabilitiesCompositorEffectcraftSessionDrive;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionDriveProtocol;
    use psd_compositor::taxonomy_compositor_vo::SessionPreparationParams;
    use psd_scripting::LayerManifest;
    use serde_json::json;
    use std::sync::Mutex;

    // Shared warn recorder: the subscriber writes every WARN-level event
    // containing "three_d_layers" into this Mutex<Vec<String>>.
    // Must be the only global-subscriber init in this binary.
    fn warn_recorder() -> std::sync::Arc<Mutex<Vec<String>>> {
        let shared: std::sync::Arc<Mutex<Vec<String>>> =
            std::sync::Arc::new(Mutex::new(Vec::new()));

        struct Recorder {
            rec: std::sync::Arc<Mutex<Vec<String>>>,
        }
        struct RecorderWriter {
            rec: std::sync::Arc<Mutex<Vec<String>>>,
        }
        impl std::io::Write for RecorderWriter {
            fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
                let msg = String::from_utf8_lossy(buf).to_string();
                if msg.contains("three_d_layers")
                    && let Ok(mut g) = self.rec.lock()
                {
                    g.push(msg);
                }
                Ok(buf.len())
            }
            fn flush(&mut self) -> std::io::Result<()> {
                Ok(())
            }
        }
        // HRTB impl: `MakeWriter<'writer>` must hold for every lifetime.
        impl<'writer> tracing_subscriber::fmt::MakeWriter<'writer> for Recorder {
            type Writer = Box<dyn std::io::Write + Send + 'writer>;
            fn make_writer(&'writer self) -> Self::Writer {
                Box::new(RecorderWriter {
                    rec: self.rec.clone(),
                })
            }
        }

        match tracing_subscriber::fmt()
            .with_ansi(false)
            .with_max_level(tracing::Level::WARN)
            .with_writer(Recorder {
                rec: shared.clone(),
            })
            .try_init()
        {
            Ok(()) => {}
            Err(e) => {
                eprintln!(
                    "S1 recorder: global tracing subscriber already initialized ({e:?}); warn capture will see nothing"
                );
            }
        }
        shared
    }

    #[test]
    fn drive_session_three_d_guard_warns_with_counts_on_missing_entries() {
        let shared = warn_recorder();

        let dir = tempfile::tempdir().expect("tempdir");
        let ecproj_path = dir.path().join("out.ecproj");
        let source_path = dir.path().join("in.psd");
        std::fs::write(&source_path, b"fake psd").unwrap();
        let camera_manifest = dir.path().join("camera-manifest.json");
        std::fs::write(
            &camera_manifest,
            serde_json::to_string(&json!({
                "camera_keyframes": [],
                "three_d_layers": ["Layer 1", "GhostLayer"]
            }))
            .unwrap(),
        )
        .unwrap();
        let brush_manifest = dir.path().join("brush-manifest.json");
        let drag_manifest = dir.path().join("drag-manifest.json");
        let manifest_layers: Vec<LayerManifest> = vec![LayerManifest {
            id: "layer_1".to_owned(),
            name: "Layer 1".to_owned(),
            bounds: psd_shared::taxonomy_common_vo::Rect2D::default(),
            visible: true,
            sequence_folder: String::new(),
            animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::None,
            motion: String::new(),
            source_direction: String::new(),
            visible_range: (0, 0),
            duration: 0.0,
            clip_duration: 0.0,
            blend_mode: "normal".to_owned(),
            mask_texture_path: None,
        }];

        let mut session =
            psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession::with_fake_transport();
        let drive = CapabilitiesCompositorEffectcraftSessionDrive::new();
        let mask_reveal = CapabilitiesCompositorEffectcraftMaskReveal::new();
        let camera = CapabilitiesCompositorEffectcraftCamera::new();

        let params = SessionPreparationParams {
            ecproj_path: &ecproj_path,
            source_path: &source_path,
            fps_f64: 30.0,
            duration_sec: 2.0,
            total_frames: 60,
            manifest_layers: &manifest_layers,
            manifest_canvas: None,
            camera_manifest_path: &camera_manifest,
            brush_manifest_path: &brush_manifest,
            drag_manifest_path: &drag_manifest,
        };

        drive
            .drive_session_preparation(
            &mut session,
            &|| Ok(()),
            &mask_reveal,
            &camera,
            psd_compositor::contract_compositor_protocol::EffectcraftManifestApplySeams {
                drag_apply: &psd_compositor::capabilities_compositor_effectcraft_drag_apply::CapabilitiesCompositorEffectcraftDragApply::new(),
                brush_apply: &psd_compositor::capabilities_compositor_effectcraft_brush_apply::CapabilitiesCompositorEffectcraftBrushApply::new(),
            },
            params,
        )
            .expect("drive must succeed");

        // The recorder already filters to "three_d_layers" lines at write
        // time; no read-time filter needed.
        let warns: Vec<String> = shared.lock().expect("warn lock").iter().cloned().collect();
        assert_eq!(
            warns.len(),
            1,
            "exactly one three_d_layers warn must be emitted: {warns:?}"
        );
        let msg = &warns[0];
        assert!(
            msg.contains("1/2"),
            "warn must carry resolved/total counts '1/2': {msg}"
        );
        assert!(
            msg.contains("GhostLayer"),
            "warn must name the missing entry 'GhostLayer': {msg}"
        );
    }
}
