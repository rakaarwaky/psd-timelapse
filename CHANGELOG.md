# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.0.1] - 2026-11-21

## 1.0.0 (2026-11-21)

First public release. Converts layered Photoshop (.psd) documents into cinematic timelapse MP4 videos without manual screen recording.

### New

- Convert a layered Photoshop document into a cinematic timelapse video in a single command.
- Render a scene with cinematic camera moves — push-ins, pans, and reveals that follow the artwork.
- Choose how layers enter the frame, with smooth brush, drag, and slide motion.
- Adjust output size and quality so the same project renders cleanly for preview or final export.
- Preview a render before committing to a full export, to check framing and timing.
- Export to a share-ready MP4 with a fixed frame rate and format.
- Run the whole pipeline from the command line, with no manual screen recording.
- Connect external tools and agents through a scripted interface with a stable contract.
- Store all workspace files, logs, and MP4 output per-project in XDG-compliant directories.

### Fixed

- The same PSD always renders to an identical MP4 — results are reproducible, not drifting between runs.
- Layer order, framing, and timing come out correct on every run, replacing fragile manual capture.
- Deeply nested layer trees are read and classified correctly instead of silently dropping layers.
- Brush reveals stay inside the artwork boundaries and follow the layer geometry.
- Camera stays locked during render with no shake, and zoom/pan stays within the document viewport.
- Sequencing works end to end: drag completes before clipping, and the center design stays visible.

### Changed

- Replaces manual screen recording with a deterministic PSD-to-MP4 rendering pipeline.
- Introduces a versioned, documented command set and contract so scripts against this release keep working as the tool evolves.