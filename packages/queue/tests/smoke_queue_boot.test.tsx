/**
 * Smoke tests for QueueSurface boot: mounts standalone, renders header + sections.
 * AES103 prefix: smoke_
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { createElement } from "react";

import { QueueSurface } from "../src/surface_queue_component";

describe("QueueSurface smoke — standalone boot", () => {
  it("mounts QueueSurface and renders all sections", () => {
    render(
      createElement(QueueSurface, {
        active: { run: null, progress: null },
        queued: [],
        completed: [],
        onPause: () => {},
        onCancel: () => {},
      }),
    );

    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toBeInTheDocument();
  });

  it("renders active run under active processing conditions", () => {
    render(
      createElement(QueueSurface, {
        active: {
          run: {
            run_id: "r1",
            state: "compositing",
            input_path: "/data/input/art.psd",
          },
          progress: {
            run_id: "r1",
            stage: "compositing",
            current: 42,
            total: 100,
            percent: 42,
            message: "compositing layer 42",
          },
        },
        queued: [],
        completed: [],
        onPause: () => {},
        onCancel: () => {},
      }),
    );

    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(screen.getByText("art.psd")).toBeInTheDocument();
  });
});
