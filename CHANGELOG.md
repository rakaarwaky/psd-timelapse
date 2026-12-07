# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.4.5] - 2026-12-07

### Fixed

- *(aes)* Align FRD protocol counts and orchestrator subsystem counts (#494)
- *(compositor)* Align brush cursor sweep with reveal direction for horizontal layers (#496)
- *(compositor)* Increase active-layer zoom base from 1.6 to 2.5 (#498)
- *(compositor)* Make outro retreat diagonally instead of straight-back-then-slide (#500)

### Other

- Update sycan-front-shirt PSD fixture and add PNG
- Add script to flatten Hodie1.psd into flat-layer PSD

- Flattens three design panels into eight pixel-only top-level layers
- Bakes effects, masks, and blend modes into pixels so the pipeline
  can consume them without group support
- Writes a new file, leaving the original PSD untouched
## [1.4.4] - 2026-12-06

### Fixed

- Guard import-time EGL probe for headless CI runners
- Move feature-specific files out of shared, guard EGL imports, scope pytest collection
- Point purity-lock ledger at renderer crate; force CPU raster in CI
- Guard OpenGL.GL and OpenGL.error imports for headless CI
- Guard OpenGL.GL import in taxonomy_renderer_fbo_vo; exclude src from pytest collection
- *(aes)* Clear coupled lint blockers from AES405 capability extraction
- Add FBO accumulation inbound reference to clear AES501

### Other

- Replace header profile chip with glass login/logout action

- Drop the hardcoded user/profile chip from HeaderMenu, leaving only a
  glass-styled "Log in"/"Log out" pill (new .pt-header-login styles)
- Keep the `user` prop in the API for backward compatibility, but it no
  longer affects rendering
- Remove placeholder profile data (Devin Atelier) from root entry and tests
- Update header and shell tests to assert the chip is gone and the glass
  action is present with correct styling

I need to look at the patch more carefully and make sure I'm capturing the main changes the user is seeing, especially checking the root entry point to understand what's actually being modified.

Replace header profile chip with glass login/logout action

- Drop the hardcoded user/profile chip from the shared HeaderMenu; the
  header now renders only a glass-styled "Log in"/"Log out" pill
- Keep the `user` prop in the API for backward compatibility but stop
  consuming it; remove placeholder profile data from the root entry and
  shell integration tests
- Add `.pt-header-login` glass pill styles (hover/active/focus states)
- Update header unit tests to assert the chip no longer renders and the
  glass action has the expected classes in both logged-in and logged-out
  states
