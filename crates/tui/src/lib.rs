//! `psd-tui` — Interactive terminal surface for PSD Timelapse (`psd-timelapse tui`).
//!
//! One keyboard-driven screen over the same aggregates the CLI commands use: the
//! job queue (`job run|render|list|status|cancel`), the stage pipeline
//! (`debug scripting|animator|compositor`), and the workspace (`init`). It exists
//! to remove the three friction points of the plain commands: UUID copy-paste,
//! one-shot status snapshots, and hand-typed paths.
//!
//! The crate is split so behaviour is testable without a terminal:
//!
//! - **pure state** — `taxonomy_tui_state_vo`, `surface_tui_controller` (keys →
//!   state change + `TuiIntent`), `surface_tui_store` (worker report → state), and
//!   `surface_tui_screen` (state → any ratatui buffer, including `TestBackend`).
//! - **effects** — `surface_tui_session_controller` (crossterm event loop),
//!   `surface_tui_action` / `surface_pipeline_action` / `surface_workspace_action`
//!   (aggregate calls), and `root_tui_container` (the only wiring point).
//!
//! Layer shape (ARCHITECTURE.md, AES 7-layer):
//!
//! ```text
//! taxonomy_tui_*   value objects, constants, intents, worker reports, error
//! utility_tui_*    stateless formatting, text editing, styles, path mechanics
//! contract_tui_*   one dependency aggregate: the handles the surface may call
//! surface_*        smart surfaces (effects) and passive screens (drawing)
//! root_tui_*       composition: wires the five feature aggregates
//! ```
//!
//! Key map: `1`..`4` / `Tab` switch tabs; `n` new job, `r` render, `c` cancel,
//! `s` refresh, `e` edit the PSD path, `t` toggle the transport, `Enter` confirms
//! or runs, `Esc` closes a dialog, `?` opens this map, `q` quits.

#![forbid(unsafe_code)]

pub mod contract_tui_dependency_aggregate;
pub mod root_tui_container;
pub mod surface_help_screen;
pub mod surface_jobs_screen;
pub mod surface_pipeline_action;
pub mod surface_pipeline_screen;
pub mod surface_tui_action;
pub mod surface_tui_command;
pub mod surface_tui_controller;
pub mod surface_tui_layout;
pub mod surface_tui_overlay_component;
pub mod surface_tui_screen;
pub mod surface_tui_session_controller;
pub mod surface_tui_store;
pub mod surface_workspace_action;
pub mod surface_workspace_screen;
pub mod taxonomy_tui_busy_vo;
pub mod taxonomy_tui_constant;
pub mod taxonomy_tui_error;
pub mod taxonomy_tui_intent_request;
pub mod taxonomy_tui_job_vo;
pub mod taxonomy_tui_outcome_vo;
pub mod taxonomy_tui_overlay_vo;
pub mod taxonomy_tui_report_event;
pub mod taxonomy_tui_stage_vo;
pub mod taxonomy_tui_state_vo;
pub mod taxonomy_tui_tab_vo;
pub mod taxonomy_tui_toast_vo;
pub mod utility_tui_display_format;
pub mod utility_tui_environment;
pub mod utility_tui_pipeline_paths;
pub mod utility_tui_report_channel;
pub mod utility_tui_style_palette;
pub mod utility_tui_text_edit;

pub use contract_tui_dependency_aggregate::TuiDependencyAggregate;
pub use root_tui_container::TuiContainer;
pub use surface_tui_command::run_tui_command;
pub use surface_tui_controller::handle_key;
pub use surface_tui_screen::draw_screen;
pub use surface_tui_store::{apply_worker_report, merge_job_rows};
pub use taxonomy_tui_error::TuiError;
pub use taxonomy_tui_intent_request::TuiIntent;
pub use taxonomy_tui_state_vo::InteractiveTuiState;
pub use taxonomy_tui_tab_vo::TuiTab;
