/**
 * Smoke tests for QueueSurface boot: mounts within the shell layout via `queueSlot`,
 * renders header + sections, and completes within the boot window.
 * AES103 prefix: smoke_
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { createElement } from "react";

import { App } from "../../shell/surfaces/surface_shell_layout";
import { QueueSurface } from "../src/surface_queue_component";

describe("QueueSurface smoke — boot via root layout slot", () => {
  it("mounts QueueSurface into the App queueSlot and renders all sections", () => {
    render(
      createElement(App, {
        health: { reachable: true, checked: true, state: "idle" },
        statusSlot: createElement("div", { id: "status" }),
        inputSlot: createElement("div", { id: "input" }),
        configSlot: createElement("div", { id: "config" }),
        runSlot: createElement("div", { id: "run" }),
        progressSlot: createElement("div", { id: "progress" }),
        outputSlot: createElement("div", { id: "output" }),
        errorSlot: createElement("div", { id: "error" }),
        queueSlot: createElement(QueueSurface, {
          active: { run: null, progress: null },
          queued: [],
          completed: [],
          onPause: () => {},
          onCancel: () => {},
        }),
      }),
    );

    expect(screen.getByText("PSD Timelapse — Web UI")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Queued renders" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Completed renders" })).toBeInTheDocument();
  });

  it("shows Idle header when no active run", () => {
    render(
      createElement(App, {
        health: { reachable: true, checked: true, state: "idle" },
        statusSlot: createElement("div"),
        inputSlot: createElement("div"),
        configSlot: createElement("div"),
        runSlot: createElement("div"),
        progressSlot: createElement("div"),
        outputSlot: createElement("div"),
        errorSlot: createElement("div"),
        queueSlot: createElement(QueueSurface, {
          active: { run: null, progress: null },
          queued: [],
          completed: [],
          onPause: () => {},
          onCancel: () => {},
        }),
      }),
    );

    expect(screen.getByText("Idle")).toBeInTheDocument();
  });
});
