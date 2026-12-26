//! Unit tests for the stateless utility helpers in `psd-tui`.
//!
//! Formatting, text editing, and pipeline path mechanics are the pieces the key
//! controller and the renderer share, so they get their own direct coverage.

use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
use psd_job::taxonomy_job_vo::{JobId, JobStatusVO};
use psd_tui::utility_tui_display_format::{
    display_path, file_label, progress_bar, short_job_id, split_at_cursor, status_glyph,
};
use psd_tui::utility_tui_pipeline_paths::{manifest_path_for, pipeline_work_dir};
use psd_tui::utility_tui_text_edit::{byte_index, edit_text};

fn press(code: KeyCode) -> KeyEvent {
    KeyEvent::new(code, KeyModifiers::NONE)
}

fn type_text(input: &mut String, cursor: &mut usize, text: &str) {
    for ch in text.chars() {
        edit_text(input, cursor, &press(KeyCode::Char(ch)));
    }
}

#[test]
fn progress_bar_fills_proportionally_and_clamps() {
    assert_eq!(progress_bar(0, 4), "░░░░");
    assert_eq!(progress_bar(50, 10), "█████░░░░░");
    assert_eq!(progress_bar(100, 3), "███");
    assert_eq!(progress_bar(250, 2), "██");
}

#[test]
fn display_path_keeps_short_paths_and_truncates_long_ones() {
    assert_eq!(display_path("fixtures/a.psd", 40), "fixtures/a.psd");
    let long = "/home/operator/projects/design/fixtures/fixture-simple.psd";
    let shown = display_path(long, 20);
    assert!(shown.chars().count() <= 20);
    assert!(shown.contains('…'));
    assert!(shown.starts_with("/home/ope"));
    assert!(shown.ends_with("imple.psd"));
    assert_eq!(display_path(long, 2), long);
}

#[test]
fn file_label_strips_directories() {
    assert_eq!(
        file_label("artifacts/fixture-simple.mp4"),
        "fixture-simple.mp4"
    );
    assert_eq!(file_label("fixture-simple.mp4"), "fixture-simple.mp4");
}

#[test]
fn short_job_id_is_eight_characters() {
    let job_id = JobId::generate();
    let short = short_job_id(&job_id);
    assert_eq!(short.chars().count(), 8);
    assert!(job_id.to_string().starts_with(&short));
}

#[test]
fn every_status_has_its_own_glyph() {
    let glyphs = [
        status_glyph(JobStatusVO::Queued),
        status_glyph(JobStatusVO::Running),
        status_glyph(JobStatusVO::Completed),
        status_glyph(JobStatusVO::Failed),
        status_glyph(JobStatusVO::Cancelled),
    ];
    for (index, glyph) in glyphs.iter().enumerate() {
        assert!(
            !glyph.is_empty(),
            "status {index} must carry a glyph so colour is never the only signal"
        );
        assert!(
            !glyphs[..index].contains(glyph),
            "glyph {glyph} is reused by two statuses"
        );
    }
}

#[test]
fn split_at_cursor_reports_before_under_and_after() {
    assert_eq!(
        split_at_cursor("abc", 1),
        ("a".to_string(), Some('b'), "c".to_string())
    );
    assert_eq!(
        split_at_cursor("abc", 3),
        ("abc".to_string(), None, String::new())
    );
}

#[test]
fn edit_text_inserts_deletes_and_moves() {
    let mut input = String::from("a.psd");
    let mut cursor = input.chars().count();
    assert!(edit_text(
        &mut input,
        &mut cursor,
        &press(KeyCode::Backspace)
    ));
    assert_eq!(input, "a.ps");
    type_text(&mut input, &mut cursor, "x");
    assert_eq!(input, "a.psx");
    assert!(edit_text(&mut input, &mut cursor, &press(KeyCode::Home)));
    assert_eq!(cursor, 0);
    assert!(edit_text(&mut input, &mut cursor, &press(KeyCode::Delete)));
    assert_eq!(input, ".psx");
    assert!(edit_text(&mut input, &mut cursor, &press(KeyCode::End)));
    assert_eq!(cursor, 4);
}

#[test]
fn edit_text_ignores_control_modified_characters() {
    let mut input = String::from("a");
    let mut cursor = 1;
    let ctrl_c = KeyEvent::new(KeyCode::Char('c'), KeyModifiers::CONTROL);
    assert!(!edit_text(&mut input, &mut cursor, &ctrl_c));
    assert_eq!(input, "a");
}

#[test]
fn byte_index_handles_multibyte_text() {
    let text = "aé.b";
    assert_eq!(byte_index(text, 0), 0);
    assert_eq!(byte_index(text, 1), 1);
    assert_eq!(byte_index(text, 2), 3);
    assert_eq!(byte_index(text, 99), text.len());
}

#[test]
fn pipeline_paths_mirror_the_debug_verbs() {
    assert_eq!(
        manifest_path_for("fixtures/a.psd"),
        "fixtures/a.manifest.json"
    );
    // `.debug/<stem>` always lands at the process cwd regardless of the PSD
    // path, mirroring `debug_work_dir_from_path` in the CLI debug surface.
    let cwd = std::env::current_dir().expect("cwd");
    assert_eq!(
        pipeline_work_dir("fixtures/a.psd"),
        cwd.join(".debug").join("a")
    );
    assert_eq!(pipeline_work_dir("b.psd"), cwd.join(".debug").join("b"));
}
