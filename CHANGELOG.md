# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.

## [1.8.0] - 2026-12-14

### Added

- Change bg to black (#592): add `--black`, `--white`, `--gray` background flags to `render`; default background is now black.

### Changed

- Apply background color to document canvas plane in compositor.
- Remove Photoshop UI shell from render pipeline (#589).
- Reduce brush ring cursor opacity from fully opaque to 60% (#587).

### Fixed

- *(renderer)* Correct GPU UI rows-strip world-Y position (#567).
- *(ci)* Scope main concurrency + add workflow_dispatch; drop setup-uv cache tar (#563).

### Other

- docs: reconcile root and module docs against live source (#595).
- Fill out compositor FRD test and metric tables (#584).
- Reframe renderer FRD and drop shipped clipping backlog item (#583).
- refactor(api): apply deep-clean SAFE+CAREFUL findings for modules/api (#565).
- Deep clean system (#579).
- refactor(animator): deep-clean — remove dead code, consolidate, fix quality issues (#569).
- deep-clean(compositor): remove 30 dead items, merge 4 utility modules, fix indexing bug (#578).
- chore(renderer): apply deep-clean SAFE+CAREFUL findings (#576).
- deep-clean debug: apply SAFE + CAREFUL merger-report findings (#574).
- dev(cli): deep-clean modules/cli — remove dead methods, fix queued-wait bug, drop dead params (#572).
- refactor(scripting): apply CAREFUL deep-clean findings (#570).

## [1.7.0] - 2026-12-13

### Fixed

- *(perf)* Update stale module import paths after shared/src consolidation (#551).
- *(animator)* Disable shot-boundary bg-fade opacity dip behind BG_FADE_ENABLED flag (#555).
- *(compositor)* Remove _HIDDEN_LAYER_NAMES filter for salip layer (#557).

### Other

- GPU bound (#541): renderer GPU performance pass (PNG rewrite skip, texture downsample, PBO readback, UI shell GPU compositing, interaction sprites, multiply/screen GPU blend, FX clip sidecar).

Older releases are available as git tags.
