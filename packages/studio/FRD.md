# FRD — studio Feature Unit

**Audience:** Engineers and QA implementing the studio landing surface in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`studio/` is the studio landing surface — a passive, marketing-grade entry surface selling Timelapse Studio. It consumes the shared `--pt-*` dark glassmorphism design system in `packages/shared/common/styles.css` and renders no business logic.

Included:

- A landing surface with hero, studio canvas mockup, feature grid, showcase reel, workflow steps, CTA, and footer.
- Dark glassmorphism tokens (`--pt-*`) and `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` classes in the shared stylesheet.

Out of scope:

- Active domain logic, API calls, or Contract/CAPabilities consumption (passive surface per AES406).
- Routing integration (deferred to PR-4).
- Tests (deferred to PR-3).
- Surface source code (deferred to PR-2).

## Functional Requirements

### FR-STUDIO-001: Studio landing surface

**Description:** The unit shall expose a passive studio landing surface that sells Timelapse Studio to motion designers and creative technologists.

#### Business Logic

- Render hero headline, subhead, dual CTA, and metrics pill bar.
- Render studio canvas mockup with layer-decomposition inspector and timeline scrub control.
- Render feature grid (Instant PSD Parsing, Layer Sequencing, Cinematic Export).
- Render showcase reel grid of video cards.
- Render workflow steps (Upload PSD → Order Layers → Render & Export).
- Render CTA banner and footer with copyright and quick links.
- All styling bound to shared `--pt-*` tokens and `.pt-*` classes in `packages/shared/common/styles.css`.
- 44px minimum touch target (`--pt-touch-target`) on all interactive controls.
- `prefers-reduced-motion` disables all animations/transitions.

#### Edge Cases

- No data source: surface is static marketing content; no loading/empty/error states.
- No route wiring: surface is not mounted until PR-4.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | `StudioLandingProps` — `className?: string`, `dataQa?: string` |
| Output | Static JSX, no side effects, no API calls |
| Protocol | None (passive surface, AES406) |
| Method | None |
| Event | None (no async behavior) |
| Error | None (no async behavior) |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Studio landing surface | renders | all required landmarks present: hero, canvas mockup, feature grid, showcase reel, workflow steps, CTA, footer |
| Interactive controls | rendered | 44px minimum touch target enforced |
| `prefers-reduced-motion` | enabled | animations and transitions disabled |
| No data source | surface is static | no loading/empty/error states |
| No route wiring | surface not mounted | no render until PR-4 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Surface source lines | < 1000 (AES301) |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | None (passive surface) |
| Aggregate | None (passive surface) |
| Method | None |
| Request | None |
| Response | None |
| Error | None |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Design | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| Shared styles | `--pt-*` design tokens + `.pt-*` classes | [packages/shared/common/styles.css](../../shared/common/styles.css) |
