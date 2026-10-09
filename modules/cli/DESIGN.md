# DESIGN — CLI Developer Utility

> Visual and interaction contract. Tokens, scales, and component anatomy.
> Audience: designers, surface engineers, TUI developers.
> Condition: [ROADMAP.md](../../ROADMAP.md) (workspace) + each feature
> [BACKLOG.md](BACKLOG.md).

## Brand & Style

### Colors

#### Base Surfaces

| Token | Value | Usage |
|-------|-------|-------|
| `--surface-base` | #1e1e1e | terminal background |
| `--surface-muted` | #2d2d2d | card backgrounds, alternate rows |
| `--surface-elevated` | #3c3c3c | overlays, popups |

#### Primary Accent

| Token | Value | Usage |
|-------|-------|-------|
| `--color-primary` | #4ec9b0 | primary actions, links, active states |

#### Secondary Accent

| Token | Value | Usage |
|-------|-------|-------|
| `--color-secondary` | #9cdcfe | secondary actions, secondary emphasis |

#### Tertiary Accent

| Token | Value | Usage |
|-------|-------|-------|
| `--color-tertiary` | #808080 | tertiary accents, low-emphasis highlights |

#### System Diagnostics

| Token | Value | Usage |
|-------|-------|-------|
| `--color-error` | #f44747 | error states, validation failures |
| `--color-warning` | #dcdcaa | warning states, caution notices |
| `--color-info` | #4ec9b0 | informational banners |
| `--color-success` | #4ec9b0 | success confirmations |

#### Hairlines and Contours

| Token | Value | Usage |
|-------|-------|-------|
| `--hairline-thin` | 1px | separator, hairline dividers |
| `--hairline-thick` | 2px | strong borders |
| `--contour-radius-sm` | 2px | small component radius |
| `--contour-radius-md` | 4px | card / dialog radius |
| `--contour-radius-lg` | 8px | overlay / modal radius |

### Typography

| Token | Value | Usage |
|-------|-------|-------|
| `--font-family-sans` | ui-monospace, monospace | body, headings |
| `--font-family-mono` | ui-monospace, monospace | code, literals |
| `--type-scale-xs` | 0.75rem/1.4 | caption |
| `--type-scale-sm` | 0.875rem/1.5 | label, helper |
| `--type-scale-md` | 1rem/1.6 | body |
| `--type-scale-lg` | 1.25rem/1.4 | heading level 3 |
| `--type-scale-xl` | 1.5rem/1.3 | heading level 2 |
| `--type-scale-xxl` | 2rem/1.2 | heading level 1 |

### Layout & Spacing

| Token | Value | Usage |
|-------|-------|-------|
| `--space-unit` | 2 | base spacing unit (chars) |
| `--space-xs` | 2 | 1 × `--space-unit` |
| `--space-sm` | 4 | 2 × `--space-unit` |
| `--space-md` | 6 | 3 × `--space-unit` |
| `--space-lg` | 8 | 4 × `--space-unit` |
| `--space-xl` | 12 | 6 × `--space-unit` |
| `--space-xxl` | 16 | 8 × `--space-unit` |

### Elevation & Depth

| Token | Value | Usage |
|-------|-------|-------|
| `--elevation-0` | none | flat surfaces |
| `--elevation-1` | ▄ | cards, panels |
| `--elevation-2` | █ | popovers, drawers |
| `--elevation-3` | ██ | dialogs, menus |
| `--elevation-overlay` | ████ | full-screen overlays |

### Shapes

| Token | Value | Usage |
|-------|-------|-------|
| `--shape-circle` | 50% | avatar, badge |
| `--shape-round-sm` | 2px | small inputs |
| `--shape-round-md` | 4px | buttons, cards |
| `--shape-round-lg` | 8px | modals, panels |

## Components

### Buttons & Triggers

| Variant | Use case | States | Token map |
|---------|----------|--------|-----------|
| primary | primary action | default / hover / pressed / disabled / focus | `--color-primary`, `--elevation-1` |
| secondary | secondary action | default / hover / pressed / disabled / focus | `--color-secondary`, `--elevation-0` |
| ghost | low-emphasis action | default / hover / pressed / disabled / focus | `--color-tertiary`, `--elevation-0` |

### Status Indicators & Chips

| Variant | Use case | Semantic | Color token | States |
|---------|----------|----------|-------------|--------|
| status-idle | idle state | info | `--color-info` | default / active / muted |
| status-running | running state | info | `--color-primary` | default / active / muted |
| status-completed | completed state | success | `--color-success` | default / active / muted |
| status-failed | failed state | error | `--color-error` | default / active / muted |
| status-cancelled | cancelled state | warning | `--color-warning` | default / active / muted |

### Input Fields & Command Bar

| Field | Role | States |
|-------|------|--------|
| label | field identifier | default / filled / error / disabled / focus |
| hint | supporting copy | default / error |
| input area | typed value | default / hover / focus / disabled |
| suffix | action button | default / loading / error |

### Navigation & Tab Bar

| Level | Role | States |
|-------|------|--------|
| global nav | workspace-level root | active / hover / selected |
| local tab | section switcher | active / inactive / disabled |
| breadcrumbs | path context | default / current |

## Reference

- PRD: [../../PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)
- Architecture: [../../ARCHITECTURE.md](../../ARCHITECTURE.md)
