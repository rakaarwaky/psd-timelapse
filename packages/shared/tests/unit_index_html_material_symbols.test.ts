/**
 * Unit assertion: index.html self-hosts Material Symbols font (AES101 unit prefix)
 *
 * Verifies that the Material Symbols Outlined font is self-hosted locally
 * (no external CDN link), the @font-face declaration in common_style.css
 * references the correct relative path with format("woff2"), the font
 * file exists on disk with valid wOF2 magic bytes and > 1MB size, and
 * the .material-symbols-outlined utility class lives in common_style.css
 * (not in home_style.css).
 */

import { describe, expect, it } from "vitest";
import { existsSync, readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const sharedSrcDir = resolve(__dirname, "../src");
const commonStylePath = resolve(sharedSrcDir, "common/common_style.css");
const homeStylePath = resolve(sharedSrcDir, "common/home_style.css");
const indexPath = resolve(sharedSrcDir, "../index.html");
const fontDir = resolve(sharedSrcDir, "fonts");
const fontPath = resolve(fontDir, "material-symbols-outlined.woff2");

const commonCss = existsSync(commonStylePath)
  ? readFileSync(commonStylePath, "utf8")
  : "";
const homeCss = existsSync(homeStylePath) ? readFileSync(homeStylePath, "utf8") : "";
const indexHtml = existsSync(indexPath) ? readFileSync(indexPath, "utf8") : "";

/** Extract the body of the first @font-face { ... } block in common_style.css */
function extractFontFaceBlock(css: string): string {
  const match = css.match(/@font-face\s*\{([^}]*)\}/);
  if (!match) return "";
  return match[1];
}

const fontFaceBody = extractFontFaceBlock(commonCss);

describe("Material Symbols font self-hosting", () => {
  it("index.html has no external Material Symbols Google Fonts link", () => {
    const hasExternal = /fonts\.googleapis\.com\/css2\?family=Material\s*Symbols/.test(
      indexHtml,
    );
    expect(hasExternal).toBe(false);
  });

  it("common_style.css contains @font-face with font-family 'Material Symbols Outlined'", () => {
    expect(fontFaceBody).toBeTruthy();
    expect(fontFaceBody).toContain('font-family: "Material Symbols Outlined"');
  });

  it("common_style.css @font-face has font-weight: 100 700 within the block", () => {
    expect(fontFaceBody).toContain("font-weight: 100 700");
  });

  it('common_style.css @font-face has font-display: block', () => {
    expect(fontFaceBody).toContain("font-display: block");
  });

  it('common_style.css @font-face has combined src: url(...) format("woff2")', () => {
    expect(fontFaceBody).toContain(
      'src: url("../fonts/material-symbols-outlined.woff2") format("woff2")',
    );
  });

  it("font file material-symbols-outlined.woff2 exists on disk", () => {
    expect(existsSync(fontPath)).toBe(true);
  });

  it("relative font path in @font-face resolves to existing file", () => {
    // Extract url(...) from the font-face body
    const urlMatch = fontFaceBody.match(/url\((["']?)([^"')]+)\1\)/);
    expect(urlMatch).toBeTruthy();
    const fontUrl = urlMatch![2];
    // Resolve relative to common_style.css directory (shared/src/common/)
    const resolved = resolve(sharedSrcDir, "common", fontUrl);
    expect(existsSync(resolved)).toBe(true);
  });

  it("font file starts with wOF2 magic bytes", () => {
    const buf = readFileSync(fontPath);
    const header = buf.toString("ascii", 0, 4);
    expect(header).toBe("wOF2");
  });

  it("font file size exceeds 1MB", () => {
    const buf = readFileSync(fontPath);
    expect(buf.length).toBeGreaterThan(1024 * 1024);
  });

  it("common_style.css contains .material-symbols-outlined base utility class", () => {
    expect(commonCss).toMatch(
      /\.material-symbols-outlined\s*\{[^}]*font-family:\s*"Material Symbols Outlined"/,
    );
  });

  it("home_style.css does NOT contain root-level .material-symbols-outlined definition", () => {
    // home_style.css should not have a bare .material-symbols-outlined { ... }
    // rule at the top level. Sub-selectors like .pt-brand-badge .material-symbols-outlined
    // are fine and should still be present.
    const rootLevelMatch = homeCss.match(
      /^\.material-symbols-outlined\s*\{/m,
    );
    expect(rootLevelMatch).toBeNull();
  });
});
