# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.

## 1.0.0 (2026-11-21)

First public release.

### New

- Convert a layered Photoshop document into a cinematic timelapse video in a single command.
- Render a layered scene as a sequence of cinematic camera moves, including push-ins, pans, and reveals that follow the artwork.
- Choose how layers enter the frame, with smooth motion for elements that slide, brush, or drag into place.
- Pick output size and quality so the same project renders cleanly whether you are previewing or exporting a final cut.
- Export straight to a share-ready MP4 with a fixed, predictable frame rate and format.
- Preview a render before committing to a full export, so you can check framing and timing first.
- Run the whole pipeline from the command line, with no manual screen recording.
- Connect external tools and agents through a scripted interface with a stable contract.

### Fixed

- Rendered output stays identical when you render the same project twice, so results are reproducible rather than drifting between runs.
- Layer order, framing, and timing now come out correct on every run, replacing the fragility of manual capture.
- Projects with deeply nested layer trees are read and classified correctly instead of silently dropping layers.

### Changed

- Replaces manual screen recording with a deterministic rendering pipeline.
- Introduces a versioned, documented set of commands and contracts, so scripts written against the first release keep working as the tool evolves.