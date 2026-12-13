//! Triple-buffered readback ring value objects for GPU frame readback.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_pbo_vo.py`.

/// Slot state inside the triple-buffered readback ring.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PboSlotState {
    /// Slot is idle and ready to receive a GPU-to-host copy.
    Idle,
    /// Slot has an in-flight asynchronous readback.
    InFlight,
    /// Slot has completed and holds readable RGBA bytes.
    Ready,
}

/// Triple-buffered pixel-pack ring state for frame readback.
#[derive(Debug, Clone)]
pub struct PboRingBufferVO {
    /// Width of each slot buffer in pixels.
    pub width: usize,
    /// Height of each slot buffer in pixels.
    pub height: usize,
    /// Current write slot index (`0..3`).
    pub index: usize,
    /// Slot states.
    pub slots: [PboSlotState; 3],
    /// Whether the ring is enabled (disabled if a driver bug is detected).
    pub enabled: bool,
}

impl PboRingBufferVO {
    /// Create a new triple-buffered ring for `(width, height)`.
    #[must_use]
    pub const fn new(width: usize, height: usize) -> Self {
        Self {
            width,
            height,
            index: 0,
            slots: [PboSlotState::Idle; 3],
            enabled: width > 0 && height > 0,
        }
    }

    /// Byte size of one frame slot (`width * height * 4`).
    #[must_use]
    pub const fn frame_bytes(&self) -> usize {
        self.width.saturating_mul(self.height).saturating_mul(4)
    }

    /// Advance the ring index and mark the previous write slot as `InFlight`.
    pub fn advance(&mut self) -> usize {
        let current = self.index;
        self.slots[current] = PboSlotState::InFlight;
        self.index = (self.index + 1) % 3;
        current
    }

    /// Disable the ring (e.g. on all-zero readback fallback).
    pub fn disable(&mut self) {
        self.enabled = false;
        self.slots = [PboSlotState::Idle; 3];
    }
}
