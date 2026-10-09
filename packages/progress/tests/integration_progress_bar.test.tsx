/**
 * AC-004: progress mirrors the Python API/System controller state.
 * - The snapshot is rendered verbatim (percent shown as reported, never
 *   recomputed client-side; the fixture deliberately mismatches percent with
 *   current/total to prove it).
 * - Polling runs at 1s and stops once the API reports a terminal state.
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "../../tests/fixture_test_api";
import { setupDashboard, startRenderThroughUi, tick } from "../../tests/fixture_test_render";

const progressRegion = () => screen.getByRole("region", { name: "Progress" });

describe("AC-004: progress mirroring and polling lifecycle", () => {
  it("renders exactly what the API reported: stage, percent, current/total, message", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", {
      body: FIXTURES.progress("r1", {
        stage: "compositing",
        current: 3,
        total: 9,
        percent: 33, // deliberately NOT 3/9 -> proves no client-side math
        message: "compositing layer 3",
      }),
    });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    await tick(0);

    expect(progressRegion()).toHaveTextContent("compositing");
    expect(progressRegion()).toHaveTextContent("33%");
    expect(progressRegion()).toHaveTextContent("(3/9)");
    expect(progressRegion()).toHaveTextContent("compositing layer 3");
    const bar = within(progressRegion()).getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "33");
    // A11y: the percent is exposed as text too, with the API message.
    expect(bar).toHaveAttribute("aria-valuemin", "0");
    expect(bar).toHaveAttribute("aria-valuemax", "100");
    expect(bar).toHaveAttribute("aria-valuetext", "33%: compositing layer 3");
  });

  it("updates to each new snapshot on the 1s poll", async () => {
    const api = new MockApi();
    let polls = 0;
    api.on("GET /api/renders/r1/progress", () => {
      polls += 1;
      return polls === 1
        ? { body: FIXTURES.progress("r1", { stage: "planning", percent: 5, message: "reading tree" }) }
        : { body: FIXTURES.progress("r1", { stage: "animating", percent: 40, message: "animating layers" }) };
    });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    await tick(0);
    expect(progressRegion()).toHaveTextContent("reading tree");
    await tick(1000);
    expect(progressRegion()).toHaveTextContent("animating layers");
    expect(progressRegion()).toHaveTextContent("40%");
  });

  it.each([
    ["completed", "resultCompleted"],
    ["failed", "resultFailed"],
    ["cancelled", "resultCancelled"],
  ] as const)("stops polling /progress once the API reports %s", async (terminal, resultKey) => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES[resultKey]("r1") });
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    await tick(1000);
    const pollsBefore = api.count("GET /api/renders/r1/progress");
    expect(pollsBefore).toBeGreaterThan(0);

    // Controller reaches terminal -> dashboard adopts it and tears down polling.
    api.controllerState = terminal;
    await tick(1000);
    await tick(1000); // let any in-flight poll settle
    expect(progressRegion()).toHaveTextContent(new RegExp(terminal, "i"));

    const pollsAfter = api.count("GET /api/renders/r1/progress");
    await tick(5000); // five more poll windows
    expect(api.count("GET /api/renders/r1/progress")).toBe(pollsAfter);
    // The run is still shown, mirroring the terminal state.
    expect(screen.getByText(/Controller state:/)).toHaveTextContent(terminal);
  });

  it("shows a non-fatal warning and keeps polling when a progress fetch transiently fails (FR-005)", async () => {
    const api = new MockApi();
    let polls = 0;
    api.on("GET /api/renders/r1/progress", () => {
      polls += 1;
      if (polls === 1) return { network: true };
      return { body: FIXTURES.progress("r1") };
    });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);
    await tick(0);
    expect(progressRegion()).toHaveTextContent(/progress fetch failed|fetch failed/i);
    await tick(1000);
    expect(progressRegion()).toHaveTextContent("animating"); // recovered, still polling
  });
});
