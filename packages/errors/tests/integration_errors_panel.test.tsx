/**
 * AC-006 / FR-006: errors display actionable messages with API error codes.
 * The machine code is primary; unknown codes render the raw string; nothing
 * is ever blank.
 */

import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi, envelope } from "../../tests/fixture_test_api";
import { setupDashboard, startRenderThroughUi, tick } from "../../tests/fixture_test_render";

const errorRegion = () => screen.getByRole("region", { name: "Errors" });

async function inspectFailsWith(api: MockApi, user: ReturnType<typeof setupDashboard>, responder: Parameters<MockApi["on"]>[1]) {
  api.on("POST /api/inspect", responder);
  await tick(0);
  await user.type(screen.getByLabelText("Local PSD path"), "/x.psd");
  await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
  await tick(0);
}

describe("AC-006: error panel", () => {
  it("renders code, human message and stage from an {error:{code,message,stage}} payload", async () => {
    const api = new MockApi();
    api.on("GET /api/config", envelope(422, "CONFIG_INVALID", "crf must be within 0..51", "config"));
    setupDashboard(api);
    await tick(0);

    expect(errorRegion()).toHaveTextContent("CONFIG_INVALID");
    expect(errorRegion()).toHaveTextContent("crf must be within 0..51");
    expect(errorRegion()).toHaveTextContent("(stage: config)");
    expect(screen.getByTestId("error-code").textContent).toBe("CONFIG_INVALID");
  });

  it("renders an unknown error code raw (never mapped, never blank)", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    await inspectFailsWith(api, user, envelope(400, "TOTALLY_UNKNOWN_CODE_XYZ", "surprise", "inspect"));

    expect(screen.getByTestId("error-code").textContent).toBe("TOTALLY_UNKNOWN_CODE_XYZ");
    expect(screen.getByTestId("error-message").textContent).toBe("surprise");
  });

  it("falls back to an HTTP-status code and a non-empty message when the envelope is malformed", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    await inspectFailsWith(api, user, envelope(500, "", "", ""));

    expect(screen.getByTestId("error-code").textContent).toBe("HTTP_500");
    expect(screen.getByTestId("error-message").textContent).not.toBe("");
  });

  it("surfaces a terminal run's structured error from GET /api/renders/{id} (FR-006)", async () => {
    const api = new MockApi();
    api.on("GET /api/renders/r1/progress", { body: FIXTURES.progress("r1") });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultFailed("r1") });
    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);

    api.controllerState = "failed";
    await tick(1000);
    expect(errorRegion()).toHaveTextContent("RENDER_FAILED");
    expect(errorRegion()).toHaveTextContent("Encoder crashed.");
    expect(errorRegion()).toHaveTextContent("encoding");
  });

  it("keeps the primary error visible and dismissible", async () => {
    const api = new MockApi();
    api.on("GET /api/config", envelope(500, "BOOM", "kaboom", "config"));
    setupDashboard(api);
    await tick(0);
    expect(errorRegion()).toHaveTextContent("BOOM");

    fireEvent.click(screen.getByRole("button", { name: "Dismiss error" }));
    await tick(0);
    expect(errorRegion()).toHaveTextContent("No errors reported");
  });

  it("moves focus to the panel when a new error appears", async () => {
    const api = new MockApi();
    api.on("GET /api/config", envelope(500, "BOOM", "kaboom", "config"));
    setupDashboard(api);
    await tick(0);
    // The panel is the role=alert inside the Errors region.
    const alert = within(errorRegion()).getByRole("alert");
    expect(document.activeElement).toBe(alert);
  });

  it("dismiss calls the controller's dismissError and clears the panel", async () => {
    const api = new MockApi();
    api.on("GET /api/config", envelope(500, "BOOM", "kaboom", "config"));
    setupDashboard(api);
    await tick(0);
    expect(errorRegion()).toHaveTextContent("BOOM");

    fireEvent.click(screen.getByRole("button", { name: "Dismiss error" }));
    await tick(0);
    // dismissError clears the error; the panel shows the empty state.
    expect(errorRegion()).toHaveTextContent("No errors reported");
  });
});
