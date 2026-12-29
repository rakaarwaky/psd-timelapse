//! Configurable recording session shared by compositor test suites.

#[derive(Default)]
pub struct RecordingSession {
    pub calls: Vec<(String, serde_json::Value)>,
    brush_layer_id: String,
    pub cursor_imports: usize,
    pub cursor_id: Option<Result<String, String>>,
    pub import_brush_calls: usize,
    camera_id: Option<u64>,
    fail_command: Option<&'static str>,
}

impl RecordingSession {
    pub fn with_cursor_result(cursor_id: Result<String, String>) -> Self {
        Self {
            cursor_id: Some(cursor_id),
            ..Default::default()
        }
    }

    pub fn with_brush_layer_id(id: &str) -> Self {
        Self {
            calls: Vec::new(),
            brush_layer_id: id.to_owned(),
            import_brush_calls: 0,
            cursor_imports: 0,
            cursor_id: None,
            camera_id: None,
            fail_command: None,
        }
    }

    pub fn with_camera_id(camera_id: u64) -> Self {
        Self {
            camera_id: Some(camera_id),
            fail_command: None,
            calls: Vec::new(),
            brush_layer_id: String::new(),
            import_brush_calls: 0,
            cursor_imports: 0,
            cursor_id: None,
        }
    }

    pub fn without_camera_id() -> Self {
        Self {
            camera_id: None,
            fail_command: None,
            calls: Vec::new(),
            brush_layer_id: String::new(),
            import_brush_calls: 0,
            cursor_imports: 0,
            cursor_id: None,
        }
    }

    pub fn failing_on(camera_id: u64, command: &'static str) -> Self {
        Self {
            camera_id: Some(camera_id),
            fail_command: Some(command),
            calls: Vec::new(),
            brush_layer_id: String::new(),
            import_brush_calls: 0,
            cursor_imports: 0,
            cursor_id: None,
        }
    }
}

impl psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol
    for RecordingSession
{
    fn connect(
        &mut self,
        _: psd_shared::EffectcraftTransportConfig,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }
    fn exec(
        &mut self,
        command: &str,
        params: serde_json::Value,
    ) -> Result<serde_json::Value, psd_compositor::taxonomy_compositor_error::CompositorDomainError>
    {
        self.calls.push((command.to_owned(), params));
        if self.fail_command == Some(command) {
            return Err(
                psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(
                    format!("injected failure for {command}"),
                ),
            );
        }
        if command == "layer.newCamera" || command == "layer.newNull" {
            return Ok(match self.camera_id {
                Some(id) if command == "layer.newNull" => {
                    serde_json::json!({"result": {"id": id + 1}})
                }
                Some(id) => serde_json::json!({"result": {"id": id}}),
                None => serde_json::json!({"result": {}}),
            });
        }
        Ok(serde_json::json!({"ok": true}))
    }
    fn batch(
        &mut self,
        _: Vec<(String, serde_json::Value)>,
    ) -> Result<
        Vec<serde_json::Value>,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        Ok(vec![])
    }
    fn info(
        &mut self,
    ) -> Result<serde_json::Value, psd_compositor::taxonomy_compositor_error::CompositorDomainError>
    {
        Ok(serde_json::json!({}))
    }
    fn save(
        &mut self,
        _: &std::path::Path,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }
    fn close(
        &mut self,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }
    fn restore_layer_anchor(
        &mut self,
        _: u64,
        _: usize,
        _: u32,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }
    fn import_brush_overlay(
        &mut self,
    ) -> Result<
        psd_compositor::taxonomy_compositor_vo::LayerId,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        self.import_brush_calls += 1;
        let id = if self.brush_layer_id.is_empty() {
            "1".to_owned()
        } else {
            self.brush_layer_id.clone()
        };
        psd_compositor::taxonomy_compositor_vo::LayerId::parse(&id).map_err(|e| {
            psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(format!(
                "invalid brush layer id '{id}': {e}"
            ))
        })
    }

    fn import_cursor_overlay(
        &mut self,
    ) -> Result<
        psd_compositor::taxonomy_compositor_vo::LayerId,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        self.cursor_imports += 1;
        match &self.cursor_id {
            Some(Ok(id)) => {
                psd_compositor::taxonomy_compositor_vo::LayerId::parse(id).map_err(|e| {
                    psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(
                        format!("invalid cursor layer id '{id}': {e}"),
                    )
                })
            }
            Some(Err(message)) => Err(
                psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(
                    message.clone(),
                ),
            ),
            None => Ok(psd_compositor::taxonomy_compositor_vo::LayerId::new(2)),
        }
    }
}
