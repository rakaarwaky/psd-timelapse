/**
 * Unit category (AES704): StatusBar renders from its props alone — no
 * orchestrator, no polling, no timers. One component, one file.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusBar } from "../surfaces/surface_shell_status_component";
import type {
  HealthView,
  RunHandle,
} from "../../shared/api/taxonomy_shared_api_vo";

describe("StatusBar unit", () => {
  it("shows CHECKING… before the first health check lands", () => {
    render(
      <StatusBar
        health={{ reachable: false, checked: false, state: null }}
        run={null}
        progress={null}
        baseUrl="http://127.0.0.1:8000"
      />,
    );
    expect(screen.getByText("API: CHECKING…")).toBeInTheDocument();
  });

  it("shows CONNECTED with the reported controller state", () => {
    const health: HealthView = {
      reachable: true,
      checked: true,
      state: "planning",
    };
    const run: RunHandle = {
      run_id: "abcdef1234567890",
      state: "planning",
      input_path: "/data/input/art.psd",
    };
    render(
      <StatusBar
        health={health}
        run={run}
        progress={{
          run_id: "abcdef1234567890",
          stage: "planning",
          current: 1,
          total: 300,
          percent: 0,
          message: "reading layer tree",
        }}
        baseUrl="http://127.0.0.1:8000"
      />,
    );
    expect(screen.getByText("API: CONNECTED")).toBeInTheDocument();
    expect(screen.getByText(/Controller state: planning/)).toBeInTheDocument();
    expect(screen.getByText(/Run abcdef12 — planning/)).toBeInTheDocument();
  });

  it("shows the offline banner and disables nothing (passive surface)", () => {
    render(
      <StatusBar
        health={{ reachable: false, checked: true, state: null }}
        run={null}
        progress={null}
        baseUrl="http://127.0.0.1:8000"
      />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      /Local API unreachable at http:\/\/127\.0\.0\.1:8000/,
    );
  });
});
