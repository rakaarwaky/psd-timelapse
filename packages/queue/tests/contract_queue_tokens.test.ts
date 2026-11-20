/**
 * Contract test: the shared stylesheet exposes every --pt-* token and
 * glassmorphism class that the queue surface depends on.
 * AES103 prefix: contract_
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
const QUEUE_CSS = readFileSync(
  join(here, "../../shared/src/common/queue_style.css"),
  "utf8",
);
const css = COMMON_CSS + "\n" + QUEUE_CSS;

const SURFACE_TOKENS = [
  "--pt-surface-lowest",
  "--pt-surface-dim",
  "--pt-surface-low",
  "--pt-surface-container",
  "--pt-surface-high",
  "--pt-surface-highest",
  "--pt-surface-bright",
];

const BRAND_TOKENS = [
  "--pt-primary",
  "--pt-primary-container",
  "--pt-on-primary",
  "--pt-secondary",
  "--pt-secondary-container",
  "--pt-tertiary",
  "--pt-tertiary-container",
];

const TEXT_TOKENS = [
  "--pt-on-surface",
  "--pt-on-surface-variant",
  "--pt-on-surface-dim",
  "--pt-muted",
];

const TYPOGRAPHY_TOKENS = [
  "--pt-font-sans",
  "--pt-font-mono",
];

const RADIUS_TOKENS = [
  "--pt-radius-sm",
  "--pt-radius",
  "--pt-radius-md",
  "--pt-radius-lg",
  "--pt-radius-xl",
  "--pt-radius-full",
];

const SPACING_TOKENS = [
  "--pt-gutter",
  "--pt-margin",
  "--pt-space-xs",
  "--pt-space-sm",
  "--pt-space-md",
  "--pt-space-lg",
  "--pt-space-xl",
];

const BREAKPOINT_TOKENS = [
  "--pt-breakpoint-compact",
  "--pt-breakpoint-field-laptop",
  "--pt-breakpoint-studio-desktop",
];

const MOTION_TOKENS = [
  "--pt-duration-fast",
  "--pt-duration-base",
  "--pt-ease",
];

const ALL_TOKENS = [
  ...SURFACE_TOKENS,
  ...BRAND_TOKENS,
  ...TEXT_TOKENS,
  ...TYPOGRAPHY_TOKENS,
  ...RADIUS_TOKENS,
  ...SPACING_TOKENS,
  ...BREAKPOINT_TOKENS,
  ...MOTION_TOKENS,
  "--pt-touch-target",
];

describe("Queue contract: --pt-* tokens in styles.css", () => {
  it("declares every required --pt-* token in :root", () => {
    for (const t of ALL_TOKENS) {
      expect(css, `token ${t} missing from styles.css`).toContain(t);
    }
  });

  it("the --pt-touch-target token is 44px", () => {
    expect(css).toMatch(/--pt-touch-target:\s*44px/);
  });
});

describe("Queue contract: glassmorphism classes in styles.css", () => {
  it("defines .pt-glass class", () => {
    expect(css).toMatch(/\.pt-glass\s*\{/);
  });

  it("defines .pt-glass-card class", () => {
    expect(css).toMatch(/\.pt-glass-card\s*\{/);
  });

  it("defines .pt-glass-elevated class", () => {
    expect(css).toMatch(/\.pt-glass-elevated\s*\{/);
  });
});

describe("Queue contract: layout helpers in styles.css", () => {
  it("defines .pt-shell class", () => {
    expect(css).toMatch(/\.pt-shell\s*\{/);
  });

  it("defines .pt-header class", () => {
    expect(css).toMatch(/\.pt-header\s*\{/);
  });

  it("defines .pt-main class", () => {
    expect(css).toMatch(/\.pt-main\s*\{/);
  });

  it("defines .pt-grid class", () => {
    expect(css).toMatch(/\.pt-grid\s*\{/);
  });
});

describe("Queue contract: kanban banner classes in styles.css", () => {
  it("defines .pt-queue-banner class", () => {
    expect(css).toMatch(/\.pt-queue-banner\s*\{/);
  });

  it("defines .pt-queue-banner-active modifier class", () => {
    expect(css).toMatch(/\.pt-queue-banner-active\s*\{/);
  });

  it("defines .pt-queue-banner-head class", () => {
    expect(css).toMatch(/\.pt-queue-banner-head\s*\{/);
  });

  it("defines .pt-queue-banner-title class", () => {
    expect(css).toMatch(/\.pt-queue-banner-title\s*\{/);
  });

  it("defines .pt-queue-banner-actions class", () => {
    expect(css).toMatch(/\.pt-queue-banner-actions\s*\{/);
  });

  it("defines .pt-queue-banner-clear class", () => {
    expect(css).toMatch(/\.pt-queue-banner-clear\s*\{/);
  });
});
