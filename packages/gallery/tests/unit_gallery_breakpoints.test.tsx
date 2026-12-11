/**
 * Responsive breakpoint coverage for the gallery recent grid (DS-GALLERY-007).
 *
 * jsdom does not evaluate CSS media queries, so a rendered grid always
 * reports its base `grid-template-columns`. To gate the breakpoint contract
 * without a browser, this test asserts the shipped stylesheet declares the
 * three required breakpoints (1 / 2 / 3 columns) at the documented widths.
 *
 * A real cross-viewport assertion (800px → 1 col, 1200px → 2 cols,
 * 1600px → 3 cols) belongs in a Playwright e2e project, which the repo does
 * not yet have. See BACKLOG.md "Test Strategy" and "Responsive Breakpoints".
 * AES103 prefix: unit_
 */

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const cssPath = resolve(process.cwd(), "shared/src/common/gallery_style.css");

describe("GallerySurface — responsive breakpoints (DS-GALLERY-007)", () => {
  const css = readFileSync(cssPath, "utf8");

  it("declares a single-column base grid", () => {
    expect(css).toMatch(
      /\.pt-gallery-grid\s*\{[^}]*grid-template-columns:\s*1fr/,
    );
  });

  it("declares a 2-column breakpoint at >=640px", () => {
    expect(css).toMatch(
      /@media\s*\(min-width:\s*640px\)\s*\{[\s\S]*?\.pt-gallery-grid\s*\{[^}]*grid-template-columns:\s*repeat\(2,\s*1fr\)/,
    );
  });

  it("declares a 3-column breakpoint at >=1024px", () => {
    expect(css).toMatch(
      /@media\s*\(min-width:\s*1024px\)\s*\{[\s\S]*?\.pt-gallery-grid\s*\{[^}]*grid-template-columns:\s*repeat\(3,\s*1fr\)/,
    );
  });

  it("keeps list view single-column at all widths", () => {
    expect(css).toMatch(
      /\.pt-gallery-grid-list\s*\{[^}]*grid-template-columns:\s*1fr/,
    );
  });
});
