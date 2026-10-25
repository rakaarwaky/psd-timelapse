/**
 * Acceptance category (AES704): FR-001 — when the local API is unreachable,
 * the dashboard shows an obvious disconnected state without assuming the
 * pipeline is active, and recovers automatically when the API responds.
 */

import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi, down } from "../../tests/fixture_test_api";
import { setupDashboard, drive, tick } from "../../tests/fixture_test_render";

describe("FR-001: offline state is obvious and recovery is automatic", () => {
  it("shows the disconnected state and recovers without a reload", async () => {
    const api = new MockApi();
    api.on("GET /api/health", down());
    api.on("GET /api/config", { body: FIXTURES.config });
    setupDashboard(api, { defaults: false });
    await tick(0);

    // Obvious offline state.
    expect(
      await drive(
        screen.findByText(
          /Local API unreachable at http:\/\/127\.0\.0\.1:8000/i,
        ),
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("API: OFFLINE")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Start render/i }),
    ).toBeDisabled();

    // API comes back -> recovers on the next poll without a reload.
    api.on("GET /api/health", () => ({ body: FIXTURES.health("idle") }));
    await tick(1000);
    expect(screen.getByText("API: CONNECTED")).toBeInTheDocument();
    expect(screen.getByText(/Controller state: idle/)).toBeInTheDocument();
  });
});
