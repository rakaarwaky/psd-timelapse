# DESIGN — Web UI footer

## Design Overview

The footer surface is a passive React surface (`surface_footer_component.tsx`) under `packages/footer/src/`. It renders a shared site footer with copyright block, quick links, and system-status indicator. Holds no business logic; all data flows through props. Uses `.pt-footer / .pt-footer-*` classes from shared/src/common/styles.css (AES406 passive).

## Design Requirements

### DS-FOOTER-001: Footer shell

| Variant         | Use case                                         | Token                        | Value                                      |
| --------------- | ------------------------------------------------ | ---------------------------- | ------------------------------------------ |
| Footer          | Page outer frame, `aria-label="Site footer"`     | `.footer pt-shell`           | `--pt-background`, `--pt-on-surface`       |
| Footer inner    | Content container centered                       | `.footer__inner`             | `--pt-surface-lowest`, padding gutters     |
| Copyright block | Copyright line + tagline                         | `.footer__copy`              | `--pt-font-body`, `--pt-text-muted`        |
| Quick links     | Nav links in centre column                       | `.footer__links`             | flex row, `--pt-text-body`                 |
| Status indicator| System status dot + label                        | `.footer__status`            | `--pt-surface-dim`, `--pt-error`           |

### DS-FOOTER-002: Props interface

| Variant         | Use case                         | Token                                 | Value                               |
| --------------- | -------------------------------- | ------------------------------------- | ----------------------------------- |
| statusLabel     | System status label text         | `FooterProps.statusLabel`             | `string`, required                  |
| quickLinks      | Quick link list                  | `FooterProps.quickLinks`              | `FooterLink[]`, required            |
| copyright       | Copyright line text              | `FooterProps.copyright`               | `string`, required                  |

### DS-FOOTER-003: States — empty / loaded

| Variant | Use case                    | Token                                              | Value                           |
| ------- | --------------------------- | -------------------------------------------------- | --------------------------------- |
| Empty   | No footer content           | `.footer__empty pt-glass-card`, `role="status"`   | muted text, hint                  |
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
