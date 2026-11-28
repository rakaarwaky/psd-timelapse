# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.4.3] - 2026-11-28

### Fixed

- Run Vite proxy test in node environment
- Tautological secure assertion in Vite proxy regression test

### Other

- Disable uvicorn access logging in API server

Reduce log noise from per-request access lines, keeping API server output cleaner during local operation.
- Add Vite dev-server proxy for /api to psd-api :8000
- Simplify Vite proxy regression test casts
## [1.4.2] - 2026-11-28

### Added

- *(auth)* Themed login modal over the home page with inline error feedback
- *(auth)* Login modal polish — close button, autofocus, focus trap, error icon
