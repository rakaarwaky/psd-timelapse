/**
 * AC-010 / FR-009: retry after terminal state starts a clean new run.
 * POST /api/renders/{old}/retry -> the dashboard adopts the NEW run id,
 * drops previous error/output evidence, and polls only the new run.
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "../../tests/fixture_test_api";
import { setupDashboard, startRenderThroughUi, tick } from "../../tests/fixture_test_render";

const progressRegion = () => screen.getByRole("region", { name: "Progress" });

describe("AC-010: retry after terminal state", () => {
  it("POSTs retry on the old run and adopts the new run_id for all further polling", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultFailed("r1") });
    api.on("POST /api/renders/r1/retry", { body: FIXTURES.handle("r2", "validating") });
    let polls2 = 0;
    api.on("GET /api/renders/r2/progress", () => {
      polls2 += 1;
      return { body: FIXTURES.progress("r2", { stage: "planning", percent: 7, message: "re-reading tree" }) };
    });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);

    // Fail the first run via the API, not the client.
    api.controllerState = "failed";
    await tick(1000);
    await tick(0);
    expect(progressRegion()).toHaveTextContent(/failed/i);
    const polls1Before = api.count("GET /api/renders/r1/progress");

    const retryBtn = screen.getByRole("button", { name: /Retry render/i });
    expect(retryBtn).toBeEnabled();
    await user.click(retryBtn);
    // The controller now runs r2, so it no longer reports the previous run's
    // terminal state; leaving it "failed" would tell the dashboard a terminal
    // state it is contractually required to mirror.
    api.controllerState = "validating";
    await tick(0);

    expect(api.callsFor("POST /api/renders/r1/retry")).toHaveLength(1);
    // New run adopted: evidence panel now references r2, and only r2 is polled.
    expect(within(progressRegion()).getByText("r2")).toBeInTheDocument();
    expect(progressRegion()).toHaveTextContent("re-reading tree");
    await tick(3000);
    expect(api.count("GET /api/renders/r1/progress")).toBe(polls1Before);
    expect(polls2).toBeGreaterThan(1);

    // Previous error state was cleared for the new run.
    expect(screen.getByRole("region", { name: "Errors" })).toHaveTextContent("No errors reported");
  });

  it("retry is unavailable while a run is active and available from every terminal state", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCompleted("r1") });
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });
    api.on("POST /api/renders/r1/retry", { body: FIXTURES.handle("r2") });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);

    expect(screen.queryByRole("button", { name: /Retry render/i })).not.toBeInTheDocument();

    api.controllerState = "completed";
    await tick(1000);
    await tick(0);
    const retry = screen.getByRole("button", { name: /Retry render/i });
    expect(retry).toBeEnabled();
    await user.click(retry);
    await tick(0);
    expect(within(progressRegion()).getByText("r2")).toBeInTheDocument();
  });

  it("a failed retry keeps the terminal state shown and surfaces the error (FR-009 edge)", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCancelled("r1") });
    api.on("POST /api/renders/r1/retry", {
      status: 409,
      body: { error: { code: "RUN_NOT_RETRYABLE", message: "Run was cancelled by policy.", stage: "retry" } },
    });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    api.controllerState = "cancelled";
    await tick(1000);
    await tick(0);

    await user.click(screen.getByRole("button", { name: /Retry render/i }));
    await tick(0);

    const errRegion = screen.getByRole("region", { name: "Errors" });
    expect(errRegion).toHaveTextContent("RUN_NOT_RETRYABLE");
    expect(errRegion).toHaveTextContent("Run was cancelled by policy.");
    // Terminal state preserved (no new run invented).
    expect(within(progressRegion()).getByText("r1")).toBeInTheDocument();
    expect(within(progressRegion()).getByText(/cancelled/i)).toBeInTheDocument();
  });
});
