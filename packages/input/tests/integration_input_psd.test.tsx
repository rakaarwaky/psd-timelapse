/**
 * FR-002: input selection and inspection.
 * AC-006 (partial): validation failures show code + message, actionable.
 * Start is gated on a valid inspection; editing the path re-gates it.
 */

import { act, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi, envelope } from "../../tests/fixture_test_api";
import { setupDashboard, tick } from "../../tests/fixture_test_render";

const PATH_INPUT = "Local PSD path";
const input = () => screen.getByLabelText(PATH_INPUT);
const startButton = () => screen.getByRole("button", { name: /Start render/i });
const inputRegion = () => screen.getByRole("region", { name: "Input" });
const errorRegion = () => screen.getByRole("region", { name: "Errors" });

describe("FR-002: inspect before render", () => {
  it("POSTs the path to /api/inspect, renders the layer summary, and only then unlocks start", async () => {
    const api = new MockApi();
    let release: (v: unknown) => void = () => {};
    const wait = new Promise((resolve) => { release = resolve; });
    api.on("POST /api/inspect", () => ({ body: FIXTURES.inspectOk, wait }));
    const user = setupDashboard(api);
    await tick(0);

    expect(startButton()).toBeDisabled();
    await user.type(input(), "/data/input/art.psd");
    // Typing alone must not enable start (input is uninspected).
    expect(startButton()).toBeDisabled();

    // Clicking Inspect sets pending=true; the button disables and the
    // pending indicator appears while the request is in flight.
    const inspectBtn = screen.getByRole("button", { name: "Inspect PSD" });
    expect(inspectBtn).toBeEnabled();
    await user.click(inspectBtn);
    // Re-fetch the button to get the current DOM state (React may have
    // re-rendered and disabled it in place).
    const pendingBtn = screen.getByRole("button", { name: /Inspect PSD/i });
    expect(pendingBtn).toBeDisabled();
    expect(screen.getByText(/Inspecting…/i)).toBeInTheDocument();

    // Resolve the in-flight inspect request, then advance timers
    // for the health probe that adopts the run.
    await act(async () => { release(undefined); });
    await tick(1000);
    const call = api.callsFor("POST /api/inspect").at(-1);
    expect(call?.body).toEqual({ input_path: "/data/input/art.psd" });
    expect(screen.getByTestId("inspect-summary")).toHaveTextContent("3 layers");
    expect(inputRegion()).toHaveTextContent(/background.*ink.*notes/s);
    expect(startButton()).toBeEnabled();
  });

  it("blocks start and shows an actionable code+message when inspection fails validation (FR-002 / AC-006)", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    api.on("POST /api/inspect", envelope(400, "INPUT_MISSING", "No such file: /data/missing.psd", "inspect"));
    await tick(0);

    await user.type(input(), "/data/missing.psd");
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);

    expect(within(inputRegion()).getByRole("alert")).toHaveTextContent("INPUT_MISSING");
    expect(within(inputRegion()).getByRole("alert")).toHaveTextContent("No such file: /data/missing.psd");
    // The global error panel mirrors the same structured error.
    expect(errorRegion()).toHaveTextContent("INPUT_MISSING");
    expect(errorRegion()).toHaveTextContent("No such file: /data/missing.psd");
    expect(startButton()).toBeDisabled();
    expect(screen.getByText(/Start is enabled only after a successful inspection/i)).toBeInTheDocument();
  });

  it("treats a 2xx inspection that reports valid:false as invalid", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    api.on("POST /api/inspect", {
      body: {
        valid: false,
        layer_count: 0,
        layers: [],
        error: { code: "INPUT_UNSUPPORTED", message: "Extension not .psd", stage: "inspect" },
      },
    });
    await tick(0);
    await user.type(input(), "/data/input/file.png");
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);

    expect(inputRegion()).toHaveTextContent("INPUT_UNSUPPORTED");
    expect(inputRegion()).toHaveTextContent("Extension not .psd");
    expect(startButton()).toBeDisabled();
  });

  it("invalidates a previous successful inspection when the path is edited", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    await tick(0);
    await user.type(input(), "/data/input/art.psd");
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);
    expect(startButton()).toBeEnabled();

    await user.type(input(), "x");
    expect(startButton()).toBeDisabled();
    expect(screen.queryByTestId("inspect-summary")).not.toBeInTheDocument();
  });

  it("is keyboard-operable: tab reaches labelled controls, Enter activates Inspect", async () => {
    const api = new MockApi();
    const user = setupDashboard(api);
    await tick(0);
    await user.type(input(), "/data/input/art.psd");
    await user.tab();
    expect(document.activeElement).toBe(screen.getByLabelText("Output MP4 path (optional)"));
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Inspect PSD" }));
    await user.keyboard("{Enter}");
    await tick(0);
    expect(api.count("POST /api/inspect")).toBe(1);
    expect(within(inputRegion()).getByTestId("inspect-summary")).toBeInTheDocument();
  });

  it("never parses the PSD in the browser — inspection is delegated to the API (FR-002 rule)", async () => {
    const api = new MockApi();
    setupDashboard(api);
    await tick(0);
    // No file upload path exists at all: only a text field, and validation is a POST.
    expect(document.querySelector('input[type="file"]')).toBeNull();
    expect(screen.queryByRole("button", { name: /upload|browse|choose file/i })).not.toBeInTheDocument();
  });
});
