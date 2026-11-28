# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.3.0] - 2026-11-28

### Other

- Add login authentication with bearer token and gated routes

- Python API: POST /auth/login verifies username/password and issues the configured bearer token; mutating routes remain token-guarded.
- Shared auth utility: password hashing (bcrypt/passlib/scrypt/pbkdf2) plus login-configured helpers driven by PSD_AUTH_USERNAME / PSD_AUTH_PASSWORD_HASH.
- Web UI: new auth package with sessionStorage-backed token utility and a passive LoginSurface; header renders Log in or user chip + Log out.
- Root app: login/logout helpers and a route guard redirecting logged-out users from Queue/Studio/Gallery to Home.
- Add LoginFailedError for login failures

- Throw LoginFailedError instead of generic Error in login()
- Remove unused getSessionToken and HeaderMenuHero imports
- Drop import-not-found type ignores from auth password imports
- Add web UI auth package with login surface and session-backed route guards

- Introduce packages/auth with BACKLOG.md and DESIGN.md defining sessionStorage bearer token storage, LoginSurface form, and Queue/Studio/Gallery route guards
- Reorder PRD and ROADMAP feature sections to insert auth at PR-PSD-003, shifting cli/client/compositor/footer/gallery/header/home/psd/queue/renderer/scripting/shell/studio/system down one number each
- Drop unused useCallback import and HeaderMenuHero export from root web UI entry
- Remove AES compliance template and Codacy AI instructions

Delete the AES/linter violation issue template and Codacy MCP server
behavior instructions, and update the issue template contact link to
point at CONTRIBUTING.md instead of AGENTS.md.
- Move route guard unit test to shared package

- Relocate the test under packages/shared to live with the code it covers
- Update the relative import path to ../src/common/utility_auth_session
## [1.2.11] - 2026-11-27

### Fixed

- *(psd)* Decode real layer names and wire web studio to backend inspect_full (#460)
- *(ci)* Make local CI green for pytest, mypy, and AES602

### Changed

- *(ci)* Host-side dep cache for self-hosted runner (#463)
