# DESIGN — Web UI footer

## Design Overview

The footer surface is a passive React surface (`surface_footer_component.tsx`) under `packages/footer/src/`. It renders a shared site footer with copyright block, quick links, and system-status indicator. Holds no business logic; all data flows through props. Uses `.pt-footer / .pt-footer-*` classes from shared/src/common/styles.css (AES406 passive).

## Design Requirements

### DS-FOOTER-001: Footer shell

Canonical class scheme: `.pt-footer / .pt-footer-*` (the Design Overview scheme). The shared stylesheet `packages/shared/src/common/home_style.css` defines these selectors, and the sibling `packages/home/src/surface_home_footer_component.tsx` renders the same classes. The table below is the single token map; the component uses exactly these classes.

| Variant          | Use case                                     | Token                | Value                                      |
| ---------------- | -------------------------------------------- | -------------------- | ------------------------------------------ |
| Footer           | Page outer frame, `aria-label="Site footer"` | `.pt-footer`         | `--pt-background`, `--pt-on-surface`       |
| Footer inner     | Content container centered                   | `.pt-footer-inner`   | `--pt-surface-lowest`, padding gutters     |
| Copyright block  | Copyright line                               | `.pt-footer-copy`    | `--pt-font-body`, `--pt-text-muted`        |
| Quick links      | Nav links in centre column                   | `.pt-footer-links`   | flex row, `--pt-text-body`                 |
| Status indicator | System status dot + label                    | `.pt-footer-status`  | `--pt-surface-dim`, green dot (shared default) |
| Status dot       | Status color cue (always paired w/ label)    | `.pt-status-dot`     | green (shared CSS default)                   |
| Empty state      | No footer content                            | `.pt-glass-card`     | muted text, hint (see DS-FOOTER-003)         |

### DS-FOOTER-002: Props interface

| Variant         | Use case                         | Token                                 | Value                               |
| --------------- | -------------------------------- | ------------------------------------- | ----------------------------------- |
| statusLabel     | System status label text         | `FooterProps.statusLabel`             | `string`, optional (default `""`)   |
| quickLinks      | Quick link list                  | `FooterProps.quickLinks`              | `FooterLink[]`, optional (default `[]`) |
| copyright       | Copyright line text              | `FooterProps.copyright`               | `string`, required                  |

### DS-FOOTER-003: States — empty / loaded

| Variant | Use case                    | Token                                              | Value                           |
| ------- | --------------------------- | -------------------------------------------------- | --------------------------------- |
| Empty   | No footer content           | `.pt-glass-card`, `role="status"`   | muted text, hint                  |
| Loaded  | Footer rendered normally    | `.footer` shell + links                            | all tokens above                  |

### DS-FOOTER-004: Token map

| Variant      | Use case                          | Token                                                     | Value                  |
| ------------ | --------------------------------- | --------------------------------------------------------- | ---------------------- |
| Surfaces     | Glassmorphism card layers         | `--pt-surface-lowest` … `--pt-surface-bright`             | shared `--pt-*`        |
| Brand        | Primary / secondary / tertiary    | `--pt-primary` … `--pt-tertiary-container`                | shared `--pt-*`        |
| Semantic     | Error states                      | `--pt-error` / `--pt-error-container`                     | shared `--pt-*`        |
| Strokes      | Borders and outlines              | `--pt-outline` / `--pt-outline-variant`                   | shared `--pt-*`        |
| Text         | Body and labels                   | `--pt-on-surface` … `--pt-muted`                          | shared `--pt-*`        |
| Background   | Page background                   | `--pt-background` / `--pt-on-background`                  | shared `--pt-*`        |
| Typography   | Sans + mono families              | `--pt-font-sans` / `--pt-font-mono`                       | Inter + JetBrains Mono |
| Type scale   | Headlines, body, labels, timecode | `--pt-text-headline-xl` … `--pt-text-timecode`            | shared `--pt-*`        |
| Radius       | Card and media rounding           | `--pt-radius-sm` … `--pt-radius-full`                     | shared `--pt-*`        |
| Spacing      | Gutters and space scale           | `--pt-gutter` … `--pt-space-xl`                           | shared `--pt-*`        |
| Touch target | Minimum tap target                | `--pt-touch-target`                                       | shared `--pt-*`        |
| Motion       | Durations and easing              | `--pt-duration-fast` / `--pt-duration-base` / `--pt-ease` | shared `--pt-*`        |
| Import boundary | AES201 row 13 / AES406       | Taxonomy VOs + state constants + shared styles only     | contract/agent/capabilities never imported |

## Reference

| Artifact     | Purpose                                         | Link                                     |
| ------------ | ----------------------------------------------- | ---------------------------------------- |
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md)                   |
| ROADMAP      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md)           |
| BACKLOG      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md)                 |
| ARCHITECTURE | Layer model and design rules                    | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
