/**
 * Acceptance category (AES704): business requirement met.
 * Client fulfills its FR: API client, error handling, orchestrator all present.
 */

import { describe, expect, it } from "vitest";
import { createWebDependencies } from "../../root_web_container";

describe("client acceptance", () => {
  it("fulfills client feature requirements", () => {
    const deps = createWebDependencies();
    expect(deps.apiClient).toBeDefined();
    expect(deps.errorHandler).toBeDefined();
    expect(deps.orchestrator).toBeDefined();
  });
});
