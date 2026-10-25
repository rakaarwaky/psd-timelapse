/**
 * FR-001 / AC-008: API reachability in the status bar.
 * - Python API unreachable -> obvious disconnected state, controls disabled,
 *   no assumption that the pipeline is active.
 * - Recovers automatically when the API answers again.
 * - Works with zero auth headers (no JWT/accounts in P2).
 */

import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi, down } from "../../tests/fixture_test_api";
import { setupDashboard, drive, tick } from "../../tests/fixture_test_render";

describe("FR-001: local API status", () => {
  it("shows a clear disconnected state when the API cannot be reached, and recovers when it returns", async () => {
    const api = new MockApi();
    api.on("GET /api/health", down());
    api.on("GET /api/config", { body: FIXTURES.config });
    setupDashboard(api, { defaults: false });
    await tick(0);

    // Obvious offline state (banner + badge), no controller state claimed.
    expect(
      await drive(
        screen.findByText(
          /Local API unreachable at http:\/\/127\.0\.0\.1:8000/i,
        ),
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("API: OFFLINE")).toBeInTheDocument();
    expect(screen.getByText(/Controller state: —/)).toBeInTheDocument();
    // Does not assume the pipeline is active while unreachable.
    expect(
      screen.getByText(/No run tracked by this dashboard session/),
    ).toBeInTheDocument();
    // Start is disabled while offline.
    expect(
      screen.getByRole("button", { name: /Start render/i }),
    ).toBeDisabled();

    // API comes back -> state recovers on the next poll without a reload.
    api.on("GET /api/health", () => ({ body: FIXTURES.health("idle") }));
    await tick(1000);
    expect(screen.getByText("API: CONNECTED")).toBeInTheDocument();
    expect(
      screen.queryByText(/Local API unreachable/i),
    ).not.toBeInTheDocument();
    expect(screen.getByText(/Controller state: idle/)).toBeInTheDocument();
  });

  it("mirrors controller state changes made outside the dashboard (e.g. CLI start)", async () => {
    const api = new MockApi();
    setupDashboard(api); // health responder reads api.controllerState
    await tick(0);
    expect(screen.getByText(/Controller state: idle/)).toBeInTheDocument();
    api.controllerState = "planning";
    await tick(1000);
    expect(screen.getByText(/Controller state: planning/)).toBeInTheDocument();
  });

  it("moves focus to the offline banner when the API becomes unreachable", async () => {
    const api = new MockApi();
    setupDashboard(api); // healthy first
    await tick(0);
    expect(screen.getByText("API: CONNECTED")).toBeInTheDocument();

    // API goes down; the next health poll (1s) flips the banner into view.
    api.on("GET /api/health", down());
    await tick(1000);
    const banner = screen.getByText(/Local API unreachable/i);
    expect(banner).toHaveAttribute("tabindex", "-1");
    expect(document.activeElement).toBe(banner);
  });

  it("sends no authorization or cookie headers to the local API (AC-008)", async () => {
    const api = new MockApi();
    setupDashboard(api);
    await tick(0);
    expect(api.calls.length).toBeGreaterThan(0);
    for (const call of api.calls) {
      const headerNames = Object.keys(call.headers).map((h) => h.toLowerCase());
      expect(headerNames).not.toContain("authorization");
      expect(headerNames).not.toContain("cookie");
    }
  });
});
