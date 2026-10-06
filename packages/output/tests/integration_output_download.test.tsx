/**
 * AC-007 / FR-008: output retrieval and download.
 * The download link must not exist until GET /api/renders/{id}/output/meta
 * reports available:true, and never for failed/cancelled runs.
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "../../tests/fixture_test_api";
import { setupDashboard, startRenderThroughUi, tick, type DashboardUser } from "../../tests/fixture_test_render";

async function completeRun(api: MockApi, user: DashboardUser) {
  await startRenderThroughUi(user, api);
  api.controllerState = "completed";
  await tick(1000);
  await tick(0);
}

describe("AC-007: output download gating", () => {
  it("hides the download until output/meta says available:true, then links to /api/renders/{id}/output", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCompleted("r1") });
    // First meta probe: not available yet (mirrors an encoder still flushing).
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaMissing });
    const user = setupDashboard(api);
    await completeRun(api, user);

    const outputRegion = () => screen.getByRole("region", { name: "Output" });
    expect(within(outputRegion()).queryByRole("link", { name: /download/i })).not.toBeInTheDocument();
    expect(outputRegion()).toHaveTextContent(/output not available/i);
    expect(within(outputRegion()).getByRole("button", { name: "Refresh output info" })).toBeEnabled();

    // Later probe: available -> link + path + size appear.
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });
    await user.click(within(outputRegion()).getByRole("button", { name: "Refresh output info" }));
    await tick(0);

    const link = within(outputRegion()).getByRole("link", { name: /download mp4/i });
    expect(link).toHaveAttribute("href", "http://127.0.0.1:8000/api/renders/r1/output");
    expect(outputRegion()).toHaveTextContent("/data/out/art.mp4");
    expect(outputRegion()).toHaveTextContent("5.0 MiB");
  });

  it("shows no download link and no output for a failed run (FR-008)", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultFailed("r1") });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    api.controllerState = "failed";
    await tick(1000);
    await tick(0);

    expect(screen.queryByRole("link", { name: /download/i })).not.toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Output" })).toHaveTextContent(/no output/i);
    // The dashboard must not even probe output/meta for a failed run.
    expect(api.count("GET /api/renders/r1/output/meta")).toBe(0);
  });

  it("shows the completed run's saved path from terminal evidence", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCompleted("r1") });
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });
    const user = setupDashboard(api);
    await completeRun(api, user);
    expect(screen.getByRole("region", { name: "Output" })).toHaveTextContent("/data/out/art.mp4");
  });
});
