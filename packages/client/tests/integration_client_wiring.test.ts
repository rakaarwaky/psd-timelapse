/**
 * Integration category (AES704): module + DI wiring.
 * Client API client wires into DashboardOrchestrator via root container.
 */

import { describe, expect, it } from "vitest";
import { createWebDependencies } from "../../root_web_container";

describe("client integration", () => {
  it("wires api client, error handler, and orchestrator together", () => {
    const deps = createWebDependencies();
    expect(deps.apiClient).toBeDefined();
    expect(deps.errorHandler).toBeDefined();
    expect(deps.orchestrator).toBeDefined();
  });
});
