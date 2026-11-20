/**
 * PT design tokens: the shared stylesheet exposes a :root token block of
 * `--pt-*` dark design-system tokens consumed by home, studio, gallery,
 * and queue surfaces via `@shared/common`. This is a string check on the CSS,
 * not a visual regression.
 */

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { describe, expect, it } from "vitest";

const here = dirname(fileURLToPath(import.meta.url));
const COMMON_CSS = readFileSync(
  join(here, "../../shared/src/common/common_style.css"),
  "utf8",
);
const HOME_CSS = readFileSync(
  join(here, "../../shared/src/common/home_style.css"),
  "utf8",
);
const css = COMMON_CSS + "\n" + HOME_CSS;

const TOKENS = [
  /* Breakpoints */
  "--pt-breakpoint-compact",
  "--pt-breakpoint-field-laptop",
  "--pt-breakpoint-studio-desktop",
  /* Surfaces */
  "--pt-surface-lowest",
  "--pt-surface-dim",
  "--pt-surface-low",
  "--pt-surface-container",
  "--pt-surface-high",
  "--pt-surface-highest",
  "--pt-surface-bright",
  /* Brand */
  "--pt-primary",
  "--pt-primary-container",
  "--pt-on-primary",
  "--pt-secondary",
  "--pt-secondary-container",
  "--pt-tertiary",
  "--pt-tertiary-container",
  /* Semantic */
  "--pt-error",
  "--pt-error-container",
  /* Strokes */
  "--pt-outline",
  "--pt-outline-variant",
  /* Text */
  "--pt-on-surface",
  "--pt-on-surface-variant",
  "--pt-on-surface-dim",
  "--pt-muted",
  /* Background */
  "--pt-background",
  "--pt-on-background",
  /* Typography */
  "--pt-font-sans",
  "--pt-font-mono",
  /* Type scale */
  "--pt-text-headline-xl",
  "--pt-text-headline-lg",
  "--pt-text-headline-md",
  "--pt-text-headline-sm",
  "--pt-text-body-lg",
  "--pt-text-body-md",
  "--pt-text-body-sm",
  "--pt-text-label-md",
  "--pt-text-label-sm",
  "--pt-text-code-path",
  "--pt-text-timecode",
  /* Radius */
  "--pt-radius-sm",
  "--pt-radius",
  "--pt-radius-md",
  "--pt-radius-lg",
  "--pt-radius-xl",
  "--pt-radius-full",
  /* Spacing */
  "--pt-gutter",
  "--pt-margin",
  "--pt-space-xs",
  "--pt-space-sm",
  "--pt-space-md",
  "--pt-space-lg",
  "--pt-space-xl",
  /* Touch target */
  "--pt-touch-target",
  /* Motion */
  "--pt-duration-fast",
  "--pt-duration-base",
  "--pt-ease",
];

describe("PT design tokens in styles.css", () => {
  it("declares every --pt-* token in :root", () => {
    // The PT design system lives in the stylesheet's second :root block
    // (the dashboard block precedes it); target it via its comment marker.
    const marker = css.indexOf("/* Design tokens: pt");
    const start = css.indexOf(":root", marker);
    const rootBlock = css.slice(
      start,
      css.indexOf("}", start),
    );
    for (const t of TOKENS) {
      expect(rootBlock, `token ${t} missing from :root`).toContain(t);
    }
  });

  it("the touch-target token is 44px", () => {
    expect(css).toMatch(/--pt-touch-target:\s*44px/);
  });

  it("exposes glassmorphism classes .pt-glass, .pt-glass-card, .pt-glass-elevated", () => {
    expect(css).toMatch(/\.pt-glass\s*\{/);
    expect(css).toMatch(/\.pt-glass-card\s*\{/);
    expect(css).toMatch(/\.pt-glass-elevated\s*\{/);
  });

  it("exposes layout helpers .pt-shell, .pt-header, .pt-main, .pt-grid", () => {
    expect(css).toMatch(/\.pt-shell\s*\{/);
    expect(css).toMatch(/\.pt-header\s*\{/);
    expect(css).toMatch(/\.pt-main\s*\{/);
    expect(css).toMatch(/\.pt-grid\s*\{/);
  });

  it("applies backdrop-filter to .pt-glass and .pt-glass-card", () => {
    expect(css).toMatch(/\.pt-glass\s*\{[^}]*backdrop-filter:/s);
    expect(css).toMatch(/\.pt-glass-card\s*\{[^}]*backdrop-filter:/s);
  });
});
