/**
 * Unit category (AES704): HOMEPAGE_ROUTES path table — asserts exactly the
 * expected paths, each entry is a string path, and no duplicate paths.
 * Passive surface, no orchestrator, no business logic.
 */

import { describe, expect, it } from "vitest";

import { HOMEPAGE_ROUTES } from "../src/surface_homepage_router";

const EXPECTED_PATHS = ["/", "/studio", "/showcase"];

describe("HOMEPAGE_ROUTES unit", () => {
  it("has exactly the expected paths", () => {
    expect(HOMEPAGE_ROUTES).toEqual(EXPECTED_PATHS);
  });

  it("every entry is a string path", () => {
    HOMEPAGE_ROUTES.forEach((path) => {
      expect(typeof path).toBe("string");
      expect(path.startsWith("/")).toBe(true);
    });
  });

  it("contains no duplicate paths", () => {
    const uniq = new Set(HOMEPAGE_ROUTES);
    expect(uniq.size).toBe(HOMEPAGE_ROUTES.length);
  });
});
