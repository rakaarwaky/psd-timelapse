# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.2.2] - 2026-11-22

### Fixed

- Resolve post-rebase type errors in stream and container imports
- Correct e2e PSD lifecycle remove_layer layerId and async test callbacks

### Other

- Refactor client and psd aggregates to unified execute dispatch

- Unify `IClientAggregate` and `ISystemAggregate` contracts around a single `execute` dispatch entry point to satisfy AES specifications.
- Update web smart containers and hooks to route all transport calls via `aggregate.execute` helpers.
- Extract `GalleryContainer` and container utilities into separate files to satisfy file size constraints.
- Wrap PSD layer IDs, indices, and error fields in dedicated value objects.
- Add acceptance, dogfood, and end-to-end lifecycle test coverage for client-side PSD editing.
- Realign PRD and roadmap numbering to incorporate the psd member.
- Standardize public interface specs in client and psd FRDs

- Align client and psd package FRDs with the standard AES aggregate interface table format.
- Remove outdated DESIGN.md reference from renderer FRD.
- Normalize shared backlog tables to Aspect/Detail format
- Clean up unused imports in web containers and align backlog reference tables

Remove unused imports (ActiveRunRecord, loadCompletedRuns, useMemo, IClientAggregate, useRef, CompletedRunRecord) from web container entry points, and standardize BACKLOG.md reference tables across modules to a consistent PRD/Roadmap/Architecture/DESIGN format.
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
