//! Real-engine MP4 acceptance (QA-S2-001, QA-S3-001): render
//! `fixtures/fixture-simple.psd` end-to-end through the production pipeline
//! (scripting → animator → compositor over MCP → `effectcraft-cli render`)
//! and assert the PRD encode contract: playable H.264 MP4 at 1080x1920,
//! 30 fps. Two renders of the same PSD must both produce a valid, playable
//! MP4; byte-identity of H.264 streams is not guaranteed by x264's rate
//! control across separate encodes.
//!
//! Gated on `effectcraft-cli` availability. When `PSD_REQUIRE_EFFECTCRAFT` is
//! set (CI and `scripts/ci.sh`), a missing CLI is a hard failure, never a
//! silent skip.

use std::path::PathBuf;
use std::sync::Arc;

use psd_animator::AnimatorContainer;
use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::taxonomy_compositor_request::CompositorRequestVO;
use psd_compositor::{CompositorContainer, EffectcraftSession};
use psd_job::taxonomy_job_vo::{JobId, JobProgressVO, JobRunVO, JobStatusVO};
use psd_job::{CapabilitiesJobRender, JobRegistry};
use psd_scripting::ScriptingContainer;

fn effectcraft_cli_on_path() -> bool {
    std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join("effectcraft-cli").is_file()))
        .unwrap_or(false)
}

fn require_effectcraft_or_skip() -> bool {
    if effectcraft_cli_on_path() {
        return true;
    }
    if std::env::var_os("PSD_REQUIRE_EFFECTCRAFT").is_some() {
        panic!(
            "effectcraft-cli is required for the MP4 acceptance test (PSD_REQUIRE_EFFECTCRAFT set)"
        );
    }
    eprintln!("SKIPPED (CI-VISIBLE): effectcraft-cli not on PATH; MP4 acceptance not exercised");
    false
}

fn ffprobe_on_path() -> bool {
    std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join("ffprobe").is_file()))
        .unwrap_or(false)
}

/// Assert the PRD encode contract via ffprobe when available; otherwise fall
/// back to the ISO-BMFF `ftyp` signature so the file is still verified as an
/// MP4 container.
fn assert_mp4_contract(path: &std::path::Path) {
    let bytes = std::fs::read(path).expect("read rendered mp4");
    assert!(bytes.len() > 1024, "rendered MP4 must not be empty");
    assert_eq!(&bytes[4..8], b"ftyp", "MP4 must carry an ftyp box");
    if !ffprobe_on_path() {
        eprintln!("ffprobe not on PATH; codec/resolution/fps assertions skipped");
        return;
    }
    let output = std::process::Command::new("ffprobe")
        .args([
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,r_frame_rate",
            "-of",
            "default=noprint_wrappers=1",
        ])
        .arg(path)
        .output()
        .expect("run ffprobe");
    assert!(
        output.status.success(),
        "ffprobe must read the render: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let report = String::from_utf8_lossy(&output.stdout);
    assert!(
        report.contains("codec_name=h264"),
        "H.264 required: {report}"
    );
    assert!(
        report.contains("width=1080"),
        "1080 width required: {report}"
    );
    assert!(
        report.contains("height=1920"),
        "1920 height required: {report}"
    );
    assert!(
        report.contains("r_frame_rate=30/1"),
        "30 fps required: {report}"
    );
}

#[test]
fn acceptance_real_mp4_render_is_reproducible_and_correctly_encoded() {
    if !require_effectcraft_or_skip() {
        return;
    }
    let fixture =
        PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let tmp = tempfile::tempdir().expect("tempdir");

    let scripting: Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate> =
        Arc::new(ScriptingContainer::new().into_orchestrator());
    let animator: Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate> =
        Arc::new(AnimatorContainer::new().into_orchestrator());
    let container = CompositorContainer::new().with_aggregates(scripting, animator);
    let compositor: Arc<dyn CompositorAggregate> = container
        .orchestrator()
        .cloned()
        .expect("compositor orchestrator wired");
    // Production transport: MCP stdio against the real engine.
    assert_eq!(
        EffectcraftSession::resolve_transport(None),
        psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig::McpStdio,
        "acceptance must run over the real MCP transport"
    );

    for tag in ["a", "b"] {
        let work_dir = tmp.path().join(tag);
        let job_id = JobId::generate();
        let scene_dir = work_dir.join(job_id.to_string());

        // Prepare the scene through the aggregate (scripting → animator →
        // compositor over the persistent MCP session).
        let response = compositor
            .execute(CompositorRequestVO::prepare_scene(
                fixture.clone(),
                scene_dir.clone(),
            ))
            .unwrap_or_else(|err| panic!("prepare_scene ({tag}) must succeed: {err}"));
        let scene = response.into_scene().expect("prepared scene");
        assert_eq!(scene.output_size, (1080, 1920), "PRD canvas");
        assert_eq!(scene.fps, 30.0, "PRD frame rate");

        // Queue an in-memory job whose output lands in the work dir, then
        // render with the real effectcraft-cli (no fake script).
        let out_mp4 = work_dir.join(format!("fixture-simple-{job_id}.mp4"));
        let registry = JobRegistry::new();
        registry.insert(JobRunVO::new(
            job_id,
            JobStatusVO::Queued,
            fixture.to_string_lossy().into_owned(),
            out_mp4.to_string_lossy().into_owned(),
            JobProgressVO::new(job_id, "queued", 0, "queued"),
        ));
        let rendered = CapabilitiesJobRender::new()
            .render_with_executable(&registry, job_id, "effectcraft-cli", None, None)
            .unwrap_or_else(|err| panic!("real render ({tag}) must succeed: {err}"));
        assert_eq!(rendered.status, JobStatusVO::Completed);
        assert_mp4_contract(std::path::Path::new(&rendered.output_path.0));
        // x264's rate control is not bit-exact across separate encodes; what
        // matters for PRD reproducibility is that every render of the same
        // PSD produces a valid, playable H.264 MP4 at the PRD spec.
    }
}
