/**
 * FR-DASH design tokens: the shared stylesheet exposes a :root token block and
 * every component class that should consume it does. This is a string check on
 * the CSS, not a visual regression.
 */

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { describe, expect, it } from "vitest";

const here = dirname(fileURLToPath(import.meta.url));
const css = readFileSync(join(here, "../shared/common/styles.css"), "utf8");

const TOKENS = [
  "--color-bg",
  "--color-fg",
  "--color-error-bg",
  "--color-error-fg",
  "--color-offline-bg",
  "--color-offline-fg",
  "--color-connected-fg",
  "--space-1",
  "--space-2",
  "--space-3",
  "--space-4",
  "--radius",
  "--touch-target",
];

describe("DASH design tokens in styles.css", () => {
  it("declares every required token in :root", () => {
    const rootBlock = css.slice(
      css.indexOf(":root"),
      css.indexOf("}", css.indexOf(":root")),
    );
    for (const t of TOKENS) {
      expect(rootBlock, `token ${t} missing from :root`).toContain(t);
    }
  });

  it("the touch-target token is 44px", () => {
    expect(css).toMatch(/--touch-target:\s*44px/);
  });

  it("consumes tokens in .offline-banner, .error-box and controls", () => {
    expect(css).toMatch(/\.offline-banner\s*{[^}]*var\(--color-offline-bg\)/s);
    expect(css).toMatch(/\.error-box\s*{[^}]*var\(--color-error-bg\)/s);
    expect(css).toMatch(/button,\s*\n?input\s*{[^}]*var\(--touch-target\)/s);
  });

  it("applies overflow-wrap anywhere to .error-box and .output-path", () => {
    expect(css).toMatch(/\.error-box\s*{[^}]*overflow-wrap:\s*anywhere/s);
    expect(css).toMatch(/\.output-path\s*{[^}]*overflow-wrap:\s*anywhere/s);
  });
});
