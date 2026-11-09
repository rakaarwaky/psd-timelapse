# DESIGN — Web API Transport

> Visual and interaction contract. Tokens, scales, and component anatomy.
> Audience: designers, surface engineers, TUI developers.
> Condition: [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) (workspace) + each feature
> [BACKLOG.md](BACKLOG.md).

## Design Overview

The Web API Transport surface renders dashboard snapshots, stream state, and run
progress for the psd-timelapse web client. It exposes a single dashboard view
backed by the `IDashboardAggregate` contract, with tokenized visual styles for
surfaces, accents, hairlines, and elevation tiers. Component anatomy covers
buttons, status chips, parallel stream cards, input fields, and navigation so
every widget reuses the same token scale instead of ad-hoc colors.

## Design Requirements

Token-based visual style: all colors, hairlines, contours, elevation values, typography, spacing, and shapes resolve from the design token tables below. No component may hardcode a hex color or pixel value that is not declared as a token.

Component anatomy: buttons, status indicators, parallel stream cards, input fields, and the navigation tab bar follow the token scales below. Each component reuses shared tokens for radius, elevation, and spacing instead of ad-hoc values.

Colors

| Token | Value | Usage |
|-------|-------|-------|
| `--surface-base` | #ffffff | default background |
| `--surface-muted` | #f5f5f5 | card backgrounds, alternate rows |
| `--surface-elevated` | #ffffff | overlays, popups |
| `--color-primary` | #0066cc | primary actions, links, active states |
| `--color-secondary` | #666666 | secondary actions, secondary emphasis |
| `--color-tertiary` | #999999 | tertiary accents, low-emphasis highlights |
| `--color-error` | #cc0000 | error states, validation failures |
| `--color-warning` | #cc8800 | warning states, caution notices |
| `--color-info` | #0066cc | informational banners |
| `--color-success` | #008800 | success confirmations |

Hairlines and Contours

| Token | Value | Usage |
|-------|-------|-------|
| `--hairline-thin` | 1px | separator, hairline dividers |
| `--hairline-thick` | 2px | strong borders |
| `--contour-radius-sm` | 4px | small component radius |
| `--contour-radius-md` | 8px | card / dialog radius |
| `--contour-radius-lg` | 16px | overlay / modal radius |

Typography

| Token | Value | Usage |
|-------|-------|-------|
| `--font-family-sans` | system-ui, sans-serif | body, headings |
| `--font-family-mono` | ui-monospace, monospace | code, literals |
| `--type-scale-xs` | 0.75rem/1.4 | caption |
| `--type-scale-sm` | 0.875rem/1.5 | label, helper |
| `--type-scale-md` | 1rem/1.6 | body |
| `--type-scale-lg` | 1.25rem/1.4 | heading level 3 |
| `--type-scale-xl` | 1.5rem/1.3 | heading level 2 |
| `--type-scale-xxl` | 2rem/1.2 | heading level 1 |

Layout & Spacing

| Token | Value | Usage |
|-------|-------|-------|
| `--space-unit` | 8px | base spacing unit |
| `--space-xs` | 8px | 1 × `--space-unit` |
| `--space-sm` | 16px | 2 × `--space-unit` |
| `--space-md` | 24px | 3 × `--space-unit` |
| `--space-lg` | 32px | 4 × `--space-unit` |
| `--space-xl` | 48px | 6 × `--space-unit` |
| `--space-xxl` | 64px | 8 × `--space-unit` |
| `--grid-gap` | 16px | default gap between grid items |

Elevation & Depth

| Token | Value | Usage |
|-------|-------|-------|
| `--elevation-0` | none | flat surfaces |
| `--elevation-1` | 0 1px 3px rgba(0,0,0,0.1) | cards, panels |
| `--elevation-2` | 0 4px 12px rgba(0,0,0,0.15) | popovers, drawers |
| `--elevation-3` | 0 8px 24px rgba(0,0,0,0.2) | dialogs, menus |
| `--elevation-overlay` | 0 16px 48px rgba(0,0,0,0.25) | full-screen overlays |

Shapes

| Token | Value | Usage |
|-------|-------|-------|
| `--shape-circle` | 50% | avatar, badge, FAB |
| `--shape-round-sm` | 4px | small inputs |
| `--shape-round-md` | 8px | buttons, cards |
| `--shape-round-lg` | 16px | modals, panels |

Buttons & Triggers

| Variant | Use case | States | Token map |
|---------|----------|--------|-----------|
| primary | primary action | default / hover / pressed / disabled / focus | `--color-primary`, `--elevation-1` |
| secondary | secondary action | default / hover / pressed / disabled / focus | `--color-secondary`, `--elevation-0` |
| ghost | low-emphasis action | default / hover / pressed / disabled / focus | `--color-tertiary`, `--elevation-0` |

Status Indicators & Chips

| Variant | Use case | Semantic | Color token | States |
|---------|----------|----------|-------------|--------|
| status-idle | idle state | info | `--color-info` | default / active / muted |
| status-running | running state | info | `--color-primary` | default / active / muted |
| status-completed | completed state | success | `--color-success` | default / active / muted |
| status-failed | failed state | error | `--color-error` | default / active / muted |
| status-cancelled | cancelled state | warning | `--color-warning` | default / active / muted |

Parallel Stream Cards

| Field | Role |
|-------|------|
| icon / glyph | visual anchor |
| headline | one-line description |
| meta | secondary metadata |
| action trigger | primary call-to-action |
| state layer | progress / status indicator |

Input Fields & Command Bar

| Field | Role | States |
|-------|------|--------|
| label | field identifier | default / filled / error / disabled / focus |
| hint | supporting copy | default / error |
| input area | typed value | default / hover / focus / disabled |
| suffix | action button | default / loading / error |

Navigation & Tab Bar

| Level | Role | States |
|-------|------|--------|
| global nav | workspace-level root | active / hover / selected |
| local tab | section switcher | active / inactive / disabled |
| breadcrumbs | path context | default / current |

## Reference

| Artifact     | Purpose                                         | Link|
|--------------|-------------------------------------------------|------|
| PRD.md          | Business goals, user stories, and scope         | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| Backlog.md      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap.md      | Timeline, phasing, and dependencies             | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| Architecture.md | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
