//! `psd-cli` — shared parser for value-carrying CLI flags.
//!
//! Handles both `--name value` and `--name=value` forms with one set of
//! validation rules (empty value, duplicate flag, flag-like value).

use psd_shared::taxonomy_common_vo::ErrorMessage;

use crate::taxonomy_cli_error::FlagValueError;

/// Extract an optional `--name value` / `--name=value` flag from `args`.
///
/// Matching entries are removed from `args`; remaining entries keep their
/// original order so the caller can validate positionals and unknown flags.
///
/// Validation rules, shared by every verb:
/// - a missing value at the end of `args` is an error,
/// - a value starting with `-` is treated as a missing value,
/// - an empty `--name=` value is an error,
/// - repeating the flag is an error.
///
/// # Errors
///
/// Returns [`FlagValueError`] when the flag value is missing or empty, or when
/// the flag appears more than once.
pub fn take_value_flag(args: &mut Vec<&str>, name: &str) -> Result<Option<String>, FlagValueError> {
    let equals_prefix = format!("{name}=");
    let mut found: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        let arg = args[i];
        if arg == name {
            let value = args
                .get(i + 1)
                .copied()
                .ok_or_else(|| missing_value(name))?;
            if value.is_empty() || value.starts_with('-') {
                return Err(missing_value(name));
            }
            record_value(&mut found, value, name)?;
            args.drain(i..i + 2);
        } else if let Some(value) = arg.strip_prefix(&equals_prefix) {
            if value.is_empty() {
                return Err(missing_value(name));
            }
            record_value(&mut found, value, name)?;
            args.remove(i);
        } else {
            i += 1;
        }
    }
    Ok(found)
}

/// Build the missing-value error for `name`.
fn missing_value(name: &str) -> FlagValueError {
    FlagValueError::MissingValue(ErrorMessage::new(name))
}

/// Store `value` once; reject a second occurrence of the flag.
fn record_value(found: &mut Option<String>, value: &str, name: &str) -> Result<(), FlagValueError> {
    if found.is_some() {
        return Err(FlagValueError::Duplicate(ErrorMessage::new(name)));
    }
    *found = Some(value.to_owned());
    Ok(())
}
