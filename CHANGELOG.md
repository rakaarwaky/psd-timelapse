# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.2.3] - 2026-11-22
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
