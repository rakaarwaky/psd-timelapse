# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.6.0] - 2026-12-10

### Added

- *(renderer)* GPU-native overlay/color_burn blend pass (#523)

### Other

- Debug member split (#521)

## [1.5.0] - 2026-12-09

### Added

- FX-layer support end-to-end (detect, blend, mask, verify) (#504)

### Fixed

- Carry image_data through transform helpers, write layer PNGs to disk (#508)
- Implement 9 review/3 compositor findings (BE-001..BE-010) (#513)
- *(compositor)* Correct blend math and black edges for FX layers (#515)

### Other

- B10a4845 final (#506)
