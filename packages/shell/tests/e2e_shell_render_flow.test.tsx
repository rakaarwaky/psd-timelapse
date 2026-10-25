/**
 * E2E category (AES704): the full inspect → start → poll → complete →
 * download flow through the real UI against the mocked API. Proves the
 * shell status surface + orchestrator + all panels behave correctly as a
 * system under the user's intended workflow.
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "../../tests/fixture_test_api";
import {
  setupDashboard,
  startRenderThroughUi,
  tick,
} from "../../tests/fixture_test_render";

describe("E2E: local render walkthrough", () => {
  it("inspect → start → progress → completed → download link", async () => {
    const api = new MockApi();
    let polls = 0;
    api.on("GET /api/renders/r1/progress", () => {
      polls += 1;
      return {
        body:
          polls === 1
            ? FIXTURES.progress("r1", {
                stage: "planning",
                percent: 10,
                message: "reading layer tree",
              })
            : FIXTURES.progress("r1", {
                stage: "encoding",
                percent: 90,
                message: "encoding frames",
              }),
      };
    });
    api.on("GET /api/renders/r1", { body: FIXTURES.resultCompleted("r1") });
    api.on("GET /api/renders/r1/output/meta", { body: FIXTURES.metaAvailable });

    const user = setupDashboard(api);
    await startRenderThroughUi(user, api);

    expect(screen.getByTestId("inspect-summary")).toBeInTheDocument();
    expect(
      within(screen.getByRole("region", { name: "Progress" })).getByText("r1"),
    ).toBeInTheDocument();

    await tick(1000);
    expect(screen.getByRole("region", { name: "Progress" })).toHaveTextContent(
      "encoding frames",
    );

    api.controllerState = "completed";
    await tick(1000);
    await tick(0);

    const link = within(
      screen.getByRole("region", { name: "Output" }),
    ).getByRole("link", { name: /download mp4/i });
    expect(link).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/api/renders/r1/output",
    );
  });
});
