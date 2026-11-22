# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.2.1] - 2026-11-22

### Fixed

- Resolve all AES lint violations across packages

### Other

- Collapse surface APIs to single execute dispatch with VO envelopes

Replace named system aggregate methods (start_render, get_state,
get_progress, get_run_result, cancel_render, retry_render, load_config)
and client transport methods with one execute(request) entry point that
returns SystemResponseVO / ClientExecuteOutput envelopes. Update API and
CLI controllers and their tests to dispatch SystemRequestVO operations.
Add LayerIdVO and LayerIndexVO value objects and type PSD protocol layer
parameters with them instead of raw primitives.
- Format API test files with ruff

- Wrap long lines in local surface, output, and upload unit tests
- Reformat ternary and call arguments to match project line length
## [1.2.0] - 2026-11-21

### Added

- *(web)* Self-host Material Symbols font for offline studio icons (#310)
