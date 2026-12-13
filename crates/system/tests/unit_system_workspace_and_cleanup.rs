//! Unit tests for `CapabilitiesSystemWorkspace` and `utility_orphan_cleanup` (FR-SYSTEM-006).

use std::path::Path;

use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_system::utility_orphan_cleanup::scan_terminal_runs;
use psd_system::{
    CapabilitiesSystemWorkspace, ISystemWorkspaceProtocol, RenderRequestVO, SystemConfigVO,
    SystemDomainError, is_orphan_run_dir, matches_run_folder_pattern, prune_orphan_runs,
};

#[test]
fn unit_workspace_validate_prepare_cleanup_and_init() {
    let dir = tempfile::tempdir().expect("tempdir");
    let psd_path = dir.path().join("sample.psd");
    std::fs::write(&psd_path, b"8BPS").expect("write dummy psd");

    let ws = CapabilitiesSystemWorkspace::new();
    let req = RenderRequestVO::new(psd_path.clone()).expect("valid request");
    ws.validate_input(&req).expect("validate");

    let out_root = dir.path().join("out");
    let ws_root = dir.path().join("ws");
    let cfg = SystemConfigVO {
        output_dir: FilePath::from(out_root),
        workspace_dir: FilePath::from(ws_root),
        ..SystemConfigVO::default()
    };

    let run_id = Uuid::new();
    let paths = ws.prepare(run_id, &req, &cfg).expect("prepare");
    assert!(paths.output_path.value.ends_with("sample.mp4"));
    assert!(Path::new(&paths.workspace_path.value).is_dir());
    assert!(
        Path::new(&paths.log_path.value)
            .parent()
            .expect("log parent")
            .is_dir()
    );

    // Create partial output & manifest, then cleanup
    std::fs::write(&paths.output_path.value, b"partial").expect("write partial");
    let manifest_file = Path::new(&paths.workspace_path.value).join("tmp.json");
    std::fs::write(&manifest_file, b"{}").expect("write tmp");
    std::fs::write(&paths.log_path.value, b"{}\n").expect("write log");

    ws.cleanup(&paths, false).expect("cleanup");
    assert!(!Path::new(&paths.output_path.value).exists());
    assert!(!manifest_file.exists());
    // Evidence log survives cleanup
    assert!(Path::new(&paths.log_path.value).exists());

    // init_workspace creates .psdtimelapse and .gitignore
    let proj = dir.path().join("project");
    std::fs::create_dir_all(&proj).expect("mkdir proj");
    let res = ws
        .init_workspace(Some(&FilePath::from(proj.clone())))
        .expect("init_workspace");
    assert!(res.contains_key("workspace"));
    assert!(proj.join(".psdtimelapse").exists());
    assert!(proj.join(".gitignore").is_file());
}

#[test]
fn unit_orphan_cleanup_pattern_and_safety_guards() {
    assert!(matches_run_folder_pattern("hoodie-2026-12-13_10h20m30s"));
    assert!(matches_run_folder_pattern("hoodie-01-02-03-04-05-2026"));
    assert!(!matches_run_folder_pattern("venv"));
    assert!(!matches_run_folder_pattern("-2026-12-13_10h20m30s"));

    let dir = tempfile::tempdir().expect("tempdir");
    let recent_orphan = dir.path().join("hoodie-2026-12-13_10h20m30s");
    std::fs::create_dir_all(&recent_orphan).expect("mkdir");
    // Recently created folder must NOT be considered orphan due to age guard
    assert!(!is_orphan_run_dir(&recent_orphan));
    assert_eq!(prune_orphan_runs(Some(dir.path())), 0);
    assert!(recent_orphan.exists());

    // Directory containing an .mp4 file is never an orphan
    let with_mp4 = dir.path().join("hoodie-2026-12-13_10h20m31s");
    std::fs::create_dir_all(&with_mp4).expect("mkdir mp4");
    std::fs::write(with_mp4.join("hoodie.mp4"), b"mp4").expect("write mp4");
    assert!(!is_orphan_run_dir(&with_mp4));

    // Directory whose log/*.jsonl records "completed" is never an orphan
    let with_completed = dir.path().join("hoodie-2026-12-13_10h20m32s");
    std::fs::create_dir_all(with_completed.join("log")).expect("mkdir log");
    std::fs::write(
        with_completed.join("log/run.jsonl"),
        "{\"status\":\"completed\"}\n",
    )
    .expect("write completed jsonl");
    assert!(!is_orphan_run_dir(&with_completed));

    // venv directory and symlinks are skipped by prune_orphan_runs
    let venv_dir = dir.path().join("venv");
    std::fs::create_dir_all(&venv_dir).expect("mkdir venv");
    #[cfg(unix)]
    {
        let link_dst = dir.path().join("hoodie-2026-12-13_10h20m33s");
        std::os::unix::fs::symlink(&recent_orphan, &link_dst).expect("symlink");
    }
    assert_eq!(prune_orphan_runs(Some(dir.path())), 0);
    assert!(venv_dir.exists());

    // scan_terminal_runs executes cleanly
    let _ = scan_terminal_runs();
}

#[test]
fn unit_workspace_edge_cases_and_gitignore_preservation() {
    let dir = tempfile::tempdir().expect("tempdir");
    let ws = CapabilitiesSystemWorkspace::new();

    // Non-.psd file rejected by validate_input
    let txt_path = dir.path().join("notes.txt");
    std::fs::write(&txt_path, b"not a psd").expect("write txt");
    let bad_req = RenderRequestVO {
        input_path: PsdFilePathVO::from(txt_path),
        output_path: None,
        workspace_path: None,
        png_sequence: false,
        raster_backend: None,
        background: None,
    };
    let err = ws
        .validate_input(&bad_req)
        .expect_err("non-.psd must be rejected");
    assert!(matches!(err, SystemDomainError::Validation(_)));

    // prepare with png_sequence = true and explicit output_path
    let psd_path = dir.path().join("art.psd");
    std::fs::write(&psd_path, b"8BPS").expect("write psd");
    let explicit_frames = dir.path().join("custom_frames");
    let req = RenderRequestVO::new(psd_path)
        .expect("valid req")
        .with_png_sequence(true)
        .with_output_path(FilePath::from(explicit_frames.clone()));
    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };
    let paths = ws.prepare(Uuid::new(), &req, &cfg).expect("prepare");
    assert!(Path::new(&paths.output_path.value).is_dir());

    // cleanup with preserve_debug = true keeps artifacts
    let marker = Path::new(&paths.workspace_path.value).join("keep.json");
    std::fs::write(&marker, b"{}").expect("write marker");
    ws.cleanup(&paths, true).expect("cleanup preserve");
    assert!(marker.exists());
    assert!(explicit_frames.is_dir());

    // init_workspace appends to existing .gitignore using line matching (ignoring comments/prefixes)
    let proj = dir.path().join("proj_existing");
    std::fs::create_dir_all(&proj).expect("mkdir proj");
    let gitignore = proj.join(".gitignore");
    std::fs::write(&gitignore, "# .psdtimelapse\n.psdtimelapse-backup\n*.tmp\n")
        .expect("write gitignore");
    let init_res = ws
        .init_workspace(Some(&FilePath::from(proj)))
        .expect("init_workspace");
    assert!(init_res.contains_key("gitignore"));
    let updated = std::fs::read_to_string(&gitignore).expect("read gitignore");
    assert!(updated.contains("# .psdtimelapse\n"));
    assert!(updated.contains("*.tmp\n"));
    assert!(updated.lines().any(|l| l.trim() == ".psdtimelapse"));
    assert!(updated.lines().any(|l| l.trim() == ".venv"));
}
