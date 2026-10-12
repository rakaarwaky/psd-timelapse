/**
 * AC-002 / AC-003: start behavior.
 * - Start disabled while a render is active (ours or CLI-started).
 * - Single flight: no double submit while a start POST is in flight.
 * - 409 ACTIVE_JOB_CONFLICT: surfaced as code + message, state refreshed,
 *   and the dashboard adopts no run.
 */

import { act, fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "../../tests/fixture_test_api";
import { setupDashboard, startRenderThroughUi, tick } from "../../tests/fixture_test_render";

// While the start POST is in flight the button's own label is the pending state,
// so the locator has to accept both labels; the assertions below stay label-specific.
const startButton = () => screen.getByRole("button", { name: /Start render|Starting/i });
const errorRegion = () => screen.getByRole("region", { name: "Errors" });
const progressRegion = () => screen.getByRole("region", { name: "Progress" });

describe("AC-002: start disabled while a render is active", () => {
  it("disables start the moment our run is active, and re-enables only after it terminates", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);

    // Run adopted -> active.
    expect(api.count("POST /api/renders")).toBe(1);
    expect(startButton()).toBeDisabled();
    expect(screen.getByText(/A render is already active/i)).toBeInTheDocument();

    // Terminal -> controls unlock for a new run.
    api.controllerState = "completed";
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCompleted("r1") });
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });
    await tick(1000);
    expect(startButton()).toBeEnabled();
  });

  it("disables start when the API reports a busy controller even without a dashboard-tracked run (CLI conflict, FR-004)", async () => {
    const api = new MockApi();
    api.on("GET /api/health", () => ({ body: FIXTURES.health("compositing") }));
    api.on("GET /api/config", { body: FIXTURES.config });
    api.on("POST /api/inspect", { body: FIXTURES.inspectOk });
    const user = setupDashboard(api, { defaults: false });
    await tick(0);

    await user.type(screen.getByLabelText("Local PSD path"), "/data/input/art.psd");
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);

    // Inspection is valid, yet start stays blocked because the API reports an active state.
    expect(startButton()).toBeDisabled();
    expect(screen.getByText(/A render is already active/i)).toBeInTheDocument();
    expect(api.count("POST /api/renders")).toBe(0);
  });
});

describe("AC-003: a second start cannot create a second render", () => {
  it("single flight: while a start POST is in flight, extra activation cannot issue a second request", async () => {
    const api = new MockApi();
    let release: (v: unknown) => void = () => {};
    const wait = new Promise((resolve) => {
      release = resolve;
    });
    api.on("POST /api/renders", () => ({ body: FIXTURES.handle("r1"), wait }));
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api); // consumes the slow route on first click

    // In flight: the button is visibly pending and disabled.
    expect(startButton()).toBeDisabled();
    expect(startButton()).toHaveTextContent(/Starting/i);

    // A second click while pending is a no-op (single-flight).
    // fireEvent bypasses the disabled-control suppression, proving the hook's
    // own single-flight guard, not just the UI attribute.
    fireEvent.click(startButton());
    fireEvent.click(startButton());
    expect(api.count("POST /api/renders")).toBe(1);

    await act(async () => {
      release(undefined);
    });
    await tick(1000);
    expect(api.count("POST /api/renders")).toBe(1);
    expect(within(progressRegion()).getByText("r1")).toBeInTheDocument();
  });

  it("shows the pending indicator and disables the button while starting", async () => {
    const api = new MockApi();
    let release: (v: unknown) => void = () => {};
    const wait = new Promise((resolve) => {
      release = resolve;
    });
    api.on("POST /api/renders", () => ({ body: FIXTURES.handle("r1"), wait }));
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);

    // After clicking Start the button is pending before the POST resolves.
    expect(startButton()).toBeDisabled();
    expect(startButton()).toHaveTextContent(/Starting/i);

    await act(async () => {
      release(undefined);
    });
    await tick(1000);
    // After the POST resolves the run is adopted (runActive = true),
    // so the button stays disabled until the run terminates.
    expect(startButton()).toBeDisabled();
    // Terminal the run so controls unlock.
    api.controllerState = "completed";
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCompleted("r1") });
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });
    await tick(1000);
    expect(startButton()).toBeEnabled();
    expect(startButton()).toHaveTextContent(/Start render/i);
  });

  it("409 ACTIVE_JOB_CONFLICT: error code + message shown, state refreshed, no run adopted", async () => {
    const api = new MockApi();
    api.on("POST /api/renders", FIXTURES.conflict);
    const user = setupDashboard(api);
    await tick(0);
    await user.type(screen.getByLabelText("Local PSD path"), "/data/input/art.psd");
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);

    const healthProbesBefore = api.count("GET /api/health");
    await user.click(screen.getByRole("button", { name: "Start render" }));
    await tick(0);

    // Machine code + human message both rendered (AC-006 semantics).
    expect(errorRegion()).toHaveTextContent("ACTIVE_JOB_CONFLICT");
    expect(errorRegion()).toHaveTextContent("A render is already active.");
    // Exactly one start request; the conflict created no run in this dashboard.
    expect(api.count("POST /api/renders")).toBe(1);
    expect(api.count("GET /api/renders/r1/progress")).toBe(0);
    expect(within(progressRegion()).getByText(/No run started yet/i)).toBeInTheDocument();
    // State refresh: the conflict triggered an immediate health probe.
    expect(api.count("GET /api/health")).toBe(healthProbesBefore + 1);
  });
});
