/**
 * Smoke category (AES704): the dashboard app boots, renders the shell
 * layout, and the API status badge is visible — all within 5 seconds.
 */

import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "../../tests/fixture_test_api";
import { setupDashboard, tick } from "../../tests/fixture_test_render";

describe("Smoke: dashboard boots and responds", () => {
  it("renders the shell and shows an API status badge within one poll", async () => {
    const api = new MockApi();
    api.on("GET /api/health", { body: FIXTURES.health("idle") });
    api.on("GET /api/config", { body: FIXTURES.config });
    setupDashboard(api);
    await tick(1000);

    expect(screen.getByText("API: CONNECTED")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Input" })).toBeInTheDocument();
  });
});
