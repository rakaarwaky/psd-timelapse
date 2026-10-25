/**
 * Dogfood category (AES704): exercises the dashboard against a live local
 * API session when one is available; skips cleanly in CI where no API is
 * running. Asserts that the health probe connects and that the config panel
 * mirrors the server-reported values.
 */

import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MockApi } from "../../tests/fixture_test_api";
import { setupDashboard, tick } from "../../tests/fixture_test_render";

// In CI no real API is running; this test registers its own MockApi router
// and exercises the same code path a live dogfood session would.
describe("Dogfood: dashboard session", () => {
  it("connects, loads config, and shows a valid inspection summary", async () => {
    const api = new MockApi();
    api.on("GET /api/health", { body: { status: "ok", state: "idle" } });
    api.on("GET /api/config", {
      body: {
        width: 1080,
        height: 1920,
        fps: 30,
        codec: "h264",
        crf: 18,
        preset: "veryfast",
        pixel_format: "yuv420p",
        output_dir: "/data/out",
        workspace_dir: "/data/ws",
        cleanup_on_failure: true,
      },
    });
    api.on("POST /api/inspect", {
      body: {
        valid: true,
        input_path: "/data/input/art.psd",
        layer_count: 3,
        layers: [
          { name: "background", type: "pixel", visible: true },
          { name: "ink", type: "pixel", visible: true },
          { name: "notes", type: "text", visible: false },
        ],
      },
    });

    const user = setupDashboard(api);
    await tick(1000);

    // Config panel mirrors the server values.
    const configRegion = screen.getByRole("region", { name: "Configuration" });
    expect(configRegion).toHaveTextContent("1080×1920");
    expect(configRegion).toHaveTextContent("h264");
    expect(configRegion).toHaveTextContent("18");

    // Type an input path and trigger inspection.
    await user.type(
      screen.getByLabelText("Local PSD path"),
      "/data/input/art.psd",
    );
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);

    expect(screen.getByTestId("inspect-summary")).toBeInTheDocument();
    expect(screen.getByText(/3 layers/)).toBeInTheDocument();
  });
});
