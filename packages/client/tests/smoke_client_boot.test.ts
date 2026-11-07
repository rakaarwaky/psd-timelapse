/**
 * Smoke category (AES704): app boots and responds.
 * Client smoke test verifies the dependency graph resolves.
 */

import { describe, expect, it } from "vitest";
import { createWebDependencies } from "../../root_web_container";

describe("client smoke", () => {
  it("client dependency graph resolves without throwing", () => {
    expect(() => createWebDependencies()).not.toThrow();
  });
});
