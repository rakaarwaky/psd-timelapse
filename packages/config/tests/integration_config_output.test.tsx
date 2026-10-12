/**
 * FR-003: basic output configuration.
 * GET /api/config defaults are shown read-only (1080x1920, 30 FPS, h264,
 * CRF 18, yuv420p). Editing config is out of scope; a missing/failing config
 * endpoint must not block an otherwise valid render.
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MockApi, envelope } from "../../tests/fixture_test_api";
import { setupDashboard, tick } from "../../tests/fixture_test_render";

const configRegion = () => screen.getByRole("region", { name: "Configuration" });

describe("FR-003: read-only config panel", () => {
  it("renders API defaults with no editable controls", async () => {
    const api = new MockApi();
    setupDashboard(api);
    await tick(0);

    const region = configRegion();
    expect(region).toHaveTextContent("1080×1920");
    expect(region).toHaveTextContent("30");
    expect(region).toHaveTextContent("h264");
    expect(region).toHaveTextContent("18");
    expect(region).toHaveTextContent("yuv420p");
    // Read-only: no inputs/buttons/spinbuttons inside the panel.
    expect(within(region).queryAllByRole("textbox")).toHaveLength(0);
    expect(within(region).queryAllByRole("spinbutton")).toHaveLength(0);
    expect(within(region).queryAllByRole("button")).toHaveLength(0);
  });

  it("a failing config endpoint surfaces the error but does not block a valid render (FR-003 edge)", async () => {
    const api = new MockApi();
    api.on("GET /api/config", envelope(503, "CONFIG_UNAVAILABLE", "Config store cold.", "config"));
    const user = setupDashboard(api);
    await tick(0);

    expect(screen.getByRole("region", { name: "Errors" })).toHaveTextContent("CONFIG_UNAVAILABLE");
    expect(configRegion()).toHaveTextContent(/Loading configuration/i);

    await user.type(screen.getByLabelText("Local PSD path"), "/data/input/art.psd");
    await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
    await tick(0);
    expect(screen.getByRole("button", { name: /Start render/i })).toBeEnabled();
  });
});
