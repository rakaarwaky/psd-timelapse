/**
 * Unit category (AES103): the XSS guard for a composite preview URL.
 *
 * `sanitizePreviewUrl` decides whether a `previewUrl` string is safe to
 * render in an `<img src>`. It must allow only the schemes that render
 * pixels (`http`, `https`, `blob`, `data:image/*`) and drop everything
 * else so a hostile URL cannot execute script through the DOM. These
 * tests pin both halves of that contract (defect G1).
 */

import { describe, expect, it } from "vitest";

import { sanitizePreviewUrl } from "../src/surface_studio_canvas_component";

describe("sanitizePreviewUrl — XSS guard (G1)", () => {
  it("allows an http URL unchanged", () => {
    expect(sanitizePreviewUrl("http://example.com/preview.png")).toBe(
      "http://example.com/preview.png",
    );
  });

  it("allows an https URL unchanged", () => {
    expect(sanitizePreviewUrl("https://example.com/preview.png")).toBe(
      "https://example.com/preview.png",
    );
  });

  it("allows a blob object URL", () => {
    expect(sanitizePreviewUrl("blob:http://localhost/abc-123")).toBe(
      "blob:http://localhost/abc-123",
    );
  });

  it("allows a data:image URL", () => {
    const data = "data:image/png;base64,iVBORw0KGgo=";
    expect(sanitizePreviewUrl(data)).toBe(data);
  });

  it("drops a javascript: URL (XSS)", () => {
    expect(sanitizePreviewUrl("javascript:alert(1)")).toBeUndefined();
  });

  it("drops a data:text/html URL (XSS via HTML payload)", () => {
    expect(
      sanitizePreviewUrl("data:text/html,<script>alert(1)</script>"),
    ).toBeUndefined();
  });

  it("drops a bare relative path (could be hijacked)", () => {
    expect(sanitizePreviewUrl("/etc/passwd")).toBeUndefined();
    expect(sanitizePreviewUrl("../secret.png")).toBeUndefined();
  });

  it("drops an empty string", () => {
    expect(sanitizePreviewUrl("")).toBeUndefined();
  });

  it("returns undefined when the input is undefined", () => {
    expect(sanitizePreviewUrl(undefined)).toBeUndefined();
  });

  it("trims surrounding whitespace before matching", () => {
    expect(sanitizePreviewUrl("  https://example.com/x.png  ")).toBe(
      "https://example.com/x.png",
    );
  });

  it("drops a javascript: URL with surrounding whitespace", () => {
    expect(sanitizePreviewUrl("  javascript:alert(1)  ")).toBeUndefined();
  });
});
