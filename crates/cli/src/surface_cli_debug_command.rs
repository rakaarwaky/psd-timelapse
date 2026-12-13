//! Smart CLI surface for the debug aggregate.
//!
//! Delegates all visual-debug behavior to [`DebugAggregate`]. Every verb
//! dispatches through the aggregate's single `execute` entry point (AES402);
//! this surface builds the typed request VO and passes `Path` operands as
//! `FilePath` VOs.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use psd_debug::contract_debug_aggregate::DebugAggregate;
use psd_debug::taxonomy_debug_vo::{DebugRequestVO, DebugSubdirVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

use crate::taxonomy_cli_error::CliError;

/// Smart CLI surface over the debug aggregate.
pub struct DebugCommand {
    aggregate: Arc<dyn DebugAggregate>,
}

impl DebugCommand {
    /// Construct a `DebugCommand` backed by `aggregate`.
    #[must_use]
    pub fn new(aggregate: Arc<dyn DebugAggregate>) -> Self {
        Self { aggregate }
    }

    fn filepath(path: Option<&Path>) -> Option<FilePath> {
        path.map(|p| FilePath::new(p.to_string_lossy().into_owned()))
    }

    /// Resolve a debug output directory owned by the debug aggregate.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if `subdir` is invalid or the aggregate returns no path.
    pub fn debug_dir(&self, subdir: &str, explicit: Option<&Path>) -> Result<PathBuf, CliError> {
        let subdir_vo = DebugSubdirVO::new(subdir)?;
        let response = self.aggregate.execute(&DebugRequestVO::resolve_debug_dir(
            subdir_vo,
            Self::filepath(explicit),
        ))?;
        let dir = response.debug_dir.ok_or_else(|| {
            CliError::ExecutionFailed("debug aggregate returned no debug_dir".to_owned())
        })?;
        Ok(PathBuf::from(dir.value))
    }

    /// Render debug frame(s) with safe-area overlays and optional contact sheet.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if debug rendering fails.
    pub fn run_mockup(
        &self,
        file_path: PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<&Path>,
        contact_sheet: bool,
    ) -> Result<i32, CliError> {
        let response = self.aggregate.execute(&DebugRequestVO::run_mockup(
            file_path,
            frame_index,
            Self::filepath(output_dir),
            contact_sheet,
        ))?;
        Ok(response.exit_code)
    }

    /// Render isolated cursor trail and brush ring overlay debug frames.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if cursor debug rendering fails.
    pub fn run_cursor(
        &self,
        file_path: PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<&Path>,
    ) -> Result<i32, CliError> {
        let response = self.aggregate.execute(&DebugRequestVO::run_cursor(
            file_path,
            frame_index,
            Self::filepath(output_dir),
        ))?;
        Ok(response.exit_code)
    }

    /// Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if scene inspection fails.
    pub fn run_inspect(&self, file_path: PsdFilePathVO, as_json: bool) -> Result<i32, CliError> {
        let response = self
            .aggregate
            .execute(&DebugRequestVO::run_inspect(file_path, as_json))?;
        Ok(response.exit_code)
    }
}
