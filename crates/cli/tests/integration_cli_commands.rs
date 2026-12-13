//! Integration tests for CLI surface commands backed by real feature containers.

use std::path::PathBuf;

use psd_cli::root_cli_container::CliContainer;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_psd() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd")
}

#[test]
fn scripting_and_animator_commands_run_end_to_end() {
    let container = CliContainer::new();
    let psd = PsdFilePathVO::new(fixture_psd().to_string_lossy().into_owned());
    let tmp = tempfile::tempdir().expect("tempdir");
    let scripting_out = tmp.path().join("scripting.json");
    let animator_out = tmp.path().join("animator.json");

    let scripting_cmd = container.scripting_command();
    assert_eq!(scripting_cmd.run_parse(&psd).expect("parse"), 0);
    assert_eq!(scripting_cmd.run_validate(&psd).expect("validate"), 0);
    assert_eq!(scripting_cmd.run_classify(&psd).expect("classify"), 0);

    let animator_cmd = container.animator_command();
    let scripting_agg = container.scripting_aggregate();
    assert_eq!(
        animator_cmd
            .run_psd_pipeline(
                psd,
                scripting_agg.as_ref(),
                Some(ManifestPathVO::new(
                    scripting_out.to_string_lossy().into_owned()
                )),
                Some(FilePath::new(animator_out.to_string_lossy().into_owned())),
            )
            .expect("animator psd pipeline"),
        0
    );
    assert!(scripting_out.is_file());
    assert!(animator_out.is_file());
}

#[test]
fn debug_command_runs_inspect_and_mockup() {
    let container = CliContainer::new();
    let psd = PsdFilePathVO::new(fixture_psd().to_string_lossy().into_owned());
    let tmp = tempfile::tempdir().expect("tempdir");

    let debug_cmd = container.debug_command();
    assert_eq!(
        debug_cmd.run_inspect(psd.clone(), true).expect("inspect"),
        0
    );
    assert_eq!(
        debug_cmd
            .run_mockup(psd, Some(0), Some(tmp.path()), false)
            .expect("mockup"),
        0
    );
}
