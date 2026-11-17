/**
 * Unit category (AES704): HOME_ROUTES path table — asserts exactly the
 * expected paths, each entry is a string path, and no duplicate paths.
 * Passive surface, no orchestrator, no business logic.
 */

import { describe, expect, it } from "vitest";

import { HOME_ROUTES } from "../src/surface_home_router";

const EXPECTED_PATHS = ["/", "/showcase"];

describe("HOME_ROUTES unit", () => {
  it("has exactly the expected paths", () => {
    expect(HOME_ROUTES).toEqual(EXPECTED_PATHS);
  });

  it("every entry is a string path", () => {
    HOME_ROUTES.forEach((path) => {
      expect(typeof path).toBe("string");
      expect(path.startsWith("/")).toBe(true);
    });
  });

  it("contains no duplicate paths", () => {
    const uniq = new Set(HOME_ROUTES);
    expect(uniq.size).toBe(HOME_ROUTES.length);
  });
});
