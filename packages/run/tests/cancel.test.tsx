/**
 * AC-005: cancel reaches the Python API and the resulting state is shown.
 * FR-007: cancel visible only while a render is active; browser timers are
 * not a substitute for API cancellation (the route call is asserted).
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi, envelope } from "../../tests/helpers/api";
import { setupDashboard, startRenderThroughUi, tick } from "../../tests/helpers/render";

describe("AC-005: cancel", () => {
  it("POSTs /api/renders/{id}/cancel and displays the terminal CANCELLED state the API returns", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("POST /api/renders/r1/cancel", { body: { cancelled: true } });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCancelled("r1") });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    await tick(1000);

    const cancelBtn = screen.getByRole("button", { name: /Cancel render/i });
    await user.click(cancelBtn);
    await tick(0);

    expect(api.callsFor("POST /api/renders/r1/cancel")).toHaveLength(1);
    // Immediately after cancel the dashboard re-probed health (state refresh).
    expect(api.count("GET /api/health")).toBeGreaterThanOrEqual(2);

    // The controller reports cancellation on the next poll -> mirrored, and
    // cancel disappears (nothing active) while retry becomes available.
    api.controllerState = "cancelled";
    await tick(1000);
    expect(within(screen.getByRole("region", { name: "Progress" })).getByText(/cancelled/i)).toBeInTheDocument();
    expect(screen.getByText(/Controller state:/)).toHaveTextContent("cancelled");
    expect(screen.queryByRole("button", { name: /Cancel render/i })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Retry render/i })).toBeEnabled();
    // FR-008: no fabricated output for a cancelled run.
    expect(screen.queryByRole("link", { name: /download/i })).not.toBeInTheDocument();
    expect(api.count("GET /api/renders/r1/output/meta")).toBe(0);
  });

  it("hides cancel while no run is active and surfaces cancel errors without inventing state", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on(
      "POST /api/renders/r1/cancel",
      envelope(409, "NOT_CANCELLABLE", "Run already finished.", "cancel"),
    );
    const user = setupDashboard(api);
    expect(screen.queryByRole("button", { name: /Cancel render/i })).not.toBeInTheDocument();

    await startRenderThroughUi(user, api);
    await user.click(screen.getByRole("button", { name: /Cancel render/i }));
    await tick(0);

    const errorRegion = screen.getByRole("region", { name: "Errors" });
    expect(errorRegion).toHaveTextContent("NOT_CANCELLABLE");
    expect(errorRegion).toHaveTextContent("Run already finished.");
    // Latest known state preserved: run still shown as active (controller says validating).
    expect(within(screen.getByRole("region", { name: "Progress" })).getByText(/validating/i)).toBeInTheDocument();
  });
});
