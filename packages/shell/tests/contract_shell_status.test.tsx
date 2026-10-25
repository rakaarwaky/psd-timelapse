/**
 * Contract category (AES704): the shell status surface mirrors the
 * DashboardSnapshot health view — reachable, checked, state, baseUrl —
 * without calling any orchestrator action method.
 */

import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi, down } from "../../tests/fixture_test_api";
import { setupDashboard, tick } from "../../tests/fixture_test_render";

describe("LAC-008: status bar contract", () => {
  it("mirrors the health VO fields the API reports", async () => {
    const api = new MockApi();
    api.on("GET /api/health", down());
    api.on("GET /api/config", { body: FIXTURES.config });
    setupDashboard(api, { defaults: false });
    await tick(0);

    expect(screen.getByText("API: OFFLINE")).toBeInTheDocument();
    expect(screen.getByText(/Controller state: —/)).toBeInTheDocument();
    expect(
      screen.getByText(/No run tracked by this dashboard session/),
    ).toBeInTheDocument();
  });

  it("flips to CONNECTED and mirrors the reported controller state", async () => {
    const api = new MockApi();
    let reachable = false;
    api.on("GET /api/health", () =>
      reachable ? { body: FIXTURES.health("idle") } : down(),
    );
    api.on("GET /api/config", { body: FIXTURES.config });
    reachable = true;
    setupDashboard(api, { defaults: false });
    await tick(1000);

    expect(screen.getByText("API: CONNECTED")).toBeInTheDocument();
    expect(screen.getByText(/Controller state: idle/)).toBeInTheDocument();
  });
});
