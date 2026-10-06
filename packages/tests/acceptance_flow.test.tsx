/**
 * AC-001: admin runs one local render from the dashboard until the MP4 is
 * available. AC-009: every request the UI makes is on the reconciled
 * /api/* route table — nothing reaches pipeline internals, and there are
 * no /api/local/* calls from the PRD's "recommended" sketch.
 */

import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FIXTURES, MockApi } from "./fixture_test_api";
import {
  setupDashboard,
  startRenderThroughUi,
  tick,
} from "./fixture_test_render";

const RECONCILED_ROUTES = [
  /^GET \/api\/health$/,
  /^GET \/api\/config$/,
  /^POST \/api\/inspect$/,
  /^POST \/api\/renders$/,
  /^GET \/api\/renders\/[^/]+\/progress$/,
  /^GET \/api\/renders\/[^/]+$/,
  /^POST \/api\/renders\/[^/]+\/cancel$/,
  /^POST \/api\/renders\/[^/]+\/retry$/,
  /^GET \/api\/renders\/[^/]+\/output\/meta$/,
];

describe("AC-001: full local render walkthrough", () => {
  it("inspect -> start -> poll progress -> completed -> download link, in API-mirrored order", async () => {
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
    expect(screen.getByRole("region", { name: "Progress" })).toHaveTextContent(
      "reading layer tree",
    );

    await tick(1000);
    expect(screen.getByRole("region", { name: "Progress" })).toHaveTextContent(
      "encoding frames",
    );

    // Controller completes outside this click path — dashboard mirrors it.
    api.controllerState = "completed";
    await tick(1000);
    await tick(0);

    expect(screen.getByText(/Controller state:/)).toHaveTextContent(
      "completed",
    );
    const link = within(
      screen.getByRole("region", { name: "Output" }),
    ).getByRole("link", {
      name: /download mp4/i,
    });
    expect(link).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/api/renders/r1/output",
    );
    expect(screen.getByRole("region", { name: "Output" })).toHaveTextContent(
      "5.0 MiB",
    );

    // AC-009: request discipline — only reconciled /api/* routes were used.
    const keys = api.calls.map((c) => `${c.method} ${c.path}`);
    for (const key of keys) {
      expect(
        key === "GET /api/renders/r1/output" ||
          RECONCILED_ROUTES.some((re) => re.test(key)),
        `unexpected route: ${key}`,
      ).toBeTruthy();
    }
    expect(
      keys.some(
        (k) => k.startsWith("GET /api/local") || k.includes("/api/local/"),
      ),
    ).toBe(false);
  });
});
