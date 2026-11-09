# FRD — homepage Feature Unit

**Audience:** Engineers and QA implementing the marketing landing surface in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`homepage/` (`<corresponding module file>x`) is a new vertical-slice feature unit under `packages/` that owns the public-facing marketing landing surface derived from the reference glassmorphism HTML. It is design-only in PR-1: component contracts, token map, layout blueprints, import-boundary compliance, and test mapping. No component source code beyond TypeScript interface/type sketches is produced in PR-1.

Included:

- A dark carbon (#080b10 base) glassmorphism landing surface with Header/Nav, Hero (CTA + metrics), Features grid (3 cards), Showcase grid (3 video cards), Workflow (3 steps), CTA section, and Footer.
- Design tokens (`--pt-*`): breakpoints, surfaces, brand, semantic, strokes, text, background, typography, radius, spacing, touch target, motion — published in `packages/shared/common/styles.css`.
- Glassmorphism classes: `.pt-glass`, `.pt-glass-card`, `.pt-glass-elevated`.
- Layout helpers: `.pt-shell`, `.pt-header`, `.pt-main`, `.pt-grid`.
- AES role & suffix mapping (component/view/layout/router/store), import-boundary compliance per AES201 row 13, AES703 surface-folder purity, AES506 orphan compliance.
- Test mapping per AES103 prefixes + AES704 coverage.

Out of scope:

- No implementation of component bodies (JSX/CSS beyond type sketches).
- No hosted-profile concerns (auth, tenant, upload, jobs) — homepage is local-profile only (P2).
- No Python API changes; homepage is static marketing content that links into existing studio routes (`#studio`, `#showcase`).
- No stateful business logic in surfaces; store/hook hold only UI presentation state.
- No animation beyond CSS transitions already implied by the reference.

## Functional Requirements

### FR-HOMEPAGE-001: Scaffold homepage package + token map

**Description:** The unit shall establish the `packages/homepage/` package skeleton and docs trio, and publish the `--pt-*` dark design-system token map, glassmorphism recipes, and shell/layout helpers in `packages/shared/common/styles.css`.

#### Business Logic

- `packages/homepage/` contains FRD.md, BACKLOG.md, README.md, DESIGN.md, an empty `tests/` directory, and a `src/` tree surface inventory (defined in DESIGN.md §7.4).
- `packages/shared/common/styles.css` appends `--pt-*` dark design tokens (breakpoints, surfaces, brand, semantic, strokes, text, background, typography, radius, spacing, touch target, motion) following the existing `:root` convention.
- `packages/shared/common/styles.css` appends `.pt-glass`, `.pt-glass-card`, `.pt-glass-elevated` glassmorphism recipes and `.pt-shell`, `.pt-header`, `.pt-main`, `.pt-grid` layout helpers.
- No `package.json` — matches existing feature-unit convention where units are folders under the single `psd-web` package.
- Token exports are asserted via a unit test in `packages/homepage/tests/`.

#### Edge Cases

- Token test reads the shared stylesheet by path (string check on CSS, not visual regression).
- Stylesheet append must not alter existing `--color-*` / `--space-*` / `--radius` tokens consumed by the dashboard.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall establish the `packages/homepage/` package skeleton and docs trio, and publish the `--pt-*` dark design-system token map, glassmorphism recipes, and shell/layout helpers in `packages/shared/common/styles.css`. |
| Business Rules | `packages/homepage/` contains FRD.md, BACKLOG.md, README.md, DESIGN.md, an empty `tests/` directory, and a `src/` tree surface inventory. `packages/shared/common/styles.css` appends `--pt-*` dark design tokens following the existing `:root` convention and appends glassmorphism recipes and shell/layout helpers. No `package.json` — matches existing feature-unit convention. Token exports are asserted via a unit test. |
| Edge Cases | Token test reads the shared stylesheet by path (string check on CSS, not visual regression). Stylesheet append must not alter existing `--color-*` / `--space-*` / `--radius` tokens consumed by the dashboard. |
| Capability | Homepage package scaffold with `--pt-*` dark design-system token map, glassmorphism recipes, and shell/layout helpers. |
| Protocol | AES layer model + import-boundary matrix |
| Method | scaffold files per AGENTS.md package convention |
| Input | `packages/homepage/` package skeleton |
| Output | docs trio + `src/` surface inventory + `tests/` directory |
| Error | missing `--pt-*` token or misaligned role suffix |
| Event | docs trio created, token map appended to shared styles |
| Test | Homepage package scaffold creates docs trio, src surface inventory, and tests directory; unit test asserts `--pt-touch-target` = `44px` declared. |
| Metric | Token test pass rate 100% |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Homepage package scaffold creates docs trio, src surface inventory, and tests directory; unit test asserts `--pt-touch-target` = `44px` declared. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Token test pass rate 100% |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Interface | None (design only in PR-1; token map consumed via `@shared/common` CSS custom properties) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| Design | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
