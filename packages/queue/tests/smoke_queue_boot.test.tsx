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
    // S9: assert "Idle" header in first smoke test
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Queued renders" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Completed renders" })).toBeInTheDocument();
  });

  // S6: existing slots remain present when queueSlot rendered
  it("keeps existing slots present alongside queueSlot", () => {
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
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(document.getElementById("status")).toBeInTheDocument();
    expect(document.getElementById("input")).toBeInTheDocument();
    expect(document.getElementById("config")).toBeInTheDocument();
    expect(document.getElementById("run")).toBeInTheDocument();
    expect(document.getElementById("progress")).toBeInTheDocument();
    expect(document.getElementById("output")).toBeInTheDocument();
    expect(document.getElementById("error")).toBeInTheDocument();
  });

  it("boots App with active run under active processing conditions", () => {
    render(
      createElement(App, {
        health: { reachable: true, checked: true, state: "busy" },
        statusSlot: createElement("div", { id: "status" }),
        inputSlot: createElement("div", { id: "input" }),
        configSlot: createElement("div", { id: "config" }),
        runSlot: createElement("div", { id: "run" }),
        progressSlot: createElement("div", { id: "progress" }),
        outputSlot: createElement("div", { id: "output" }),
        errorSlot: createElement("div", { id: "error" }),
        queueSlot: createElement(QueueSurface, {
          active: { run: { run_id: "r1", state: "compositing", input_path: "/data/input/art.psd" }, progress: { run_id: "r1", stage: "compositing", current: 42, total: 100, percent: 42, message: "compositing layer 42" } },
          queued: [],
          completed: [],
          onPause: () => {},
          onCancel: () => {},
        }),
      }),
    );

    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(screen.getByText("art.psd")).toBeInTheDocument();
  });
});
