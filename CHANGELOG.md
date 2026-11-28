# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.4.1] - 2026-11-28

### Fixed

- *(router)* Open login prompt on gated routes and restore intended route after login
## [1.4.0] - 2026-11-28

### New

- Create, list, and delete user accounts from the command line with hashed passwords (`account create|list|delete`)
- Log in with a username and password to receive a bearer token for API routes (`/auth/login`)
- Watch render previews with captions, downloads, and layer correctness in Studio
- Upload PSDs and render them through the serial queue in Queue
- Play completed videos in Gallery with a loading state and auto-open from Queue

### Changed

- Log in now returns a structured `LoginResponse` token model

### Fixed

- Consolidated the duplicate login request model into one documented model
