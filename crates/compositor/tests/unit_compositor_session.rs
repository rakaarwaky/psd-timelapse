//! Unit tests for the EffectCraft session skeleton (PR1).

use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_shared::EffectcraftTransportConfig;
use serde_json::Value;

#[test]
fn connect_resolves_subprocess_transport() {
    let mut session = EffectcraftSession::default();
    assert!(
        session
            .connect(EffectcraftTransportConfig::Subprocess, None, None)
            .is_ok()
    );
}

#[test]
fn exec_reports_not_connected_skeleton() {
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    let err = session.exec("comp.new", Value::Null).unwrap_err();
    assert!(err.to_string().contains("not connected"));
}

#[test]
fn close_is_noop_on_skeleton() {
    let mut session = EffectcraftSession::default();
    assert!(session.close().is_ok());
}
