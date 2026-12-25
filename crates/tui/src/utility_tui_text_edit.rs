//! `psd-tui` — Single-line text editing shared by every text field.
//!
//! AES404: stateless free functions. The New job dialog and the Pipeline path
//! field both call [`edit_text`], so cursor movement, deletion, and character
//! insertion behave identically in both places.
//!
//! Cursors are character indices, not byte offsets: the path field accepts any
//! UTF-8 the operator can paste, and `byte_index` is the only place that
//! translates between the two.

use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};

/// Apply one key press to a single-line field. Returns true when consumed.
///
/// Keys with `Ctrl`/`Alt` held are deliberately not consumed as text so that
/// the global shortcuts (for example `Ctrl-C`) keep working inside a dialog.
pub fn edit_text(input: &mut String, cursor: &mut usize, key: &KeyEvent) -> bool {
    let chars = input.chars().count();
    let printable = !key
        .modifiers
        .intersects(KeyModifiers::CONTROL | KeyModifiers::ALT);
    match key.code {
        KeyCode::Backspace => {
            if *cursor > 0 {
                let start = byte_index(input, *cursor - 1);
                let end = byte_index(input, *cursor);
                input.replace_range(start..end, "");
                *cursor -= 1;
            }
            true
        }
        KeyCode::Delete => {
            if *cursor < chars {
                let start = byte_index(input, *cursor);
                let end = byte_index(input, *cursor + 1);
                input.replace_range(start..end, "");
            }
            true
        }
        KeyCode::Left => {
            *cursor = cursor.saturating_sub(1);
            true
        }
        KeyCode::Right => {
            *cursor = (*cursor + 1).min(chars);
            true
        }
        KeyCode::Home => {
            *cursor = 0;
            true
        }
        KeyCode::End => {
            *cursor = chars;
            true
        }
        KeyCode::Char(ch) if printable => {
            let at = byte_index(input, *cursor);
            input.insert(at, ch);
            *cursor += 1;
            true
        }
        _ => false,
    }
}

/// Byte offset of character index `char_idx`, clamped to the end of `s`.
#[must_use]
pub fn byte_index(s: &str, char_idx: usize) -> usize {
    s.char_indices()
        .nth(char_idx)
        .map_or(s.len(), |(offset, _)| offset)
}
