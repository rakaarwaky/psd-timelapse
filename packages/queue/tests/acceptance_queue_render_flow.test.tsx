/**
 * Acceptance tests for the queue render flow: idle → active → completed
 * state progression, the cancel gate (runId must match the active run),
 * and placeholder states when the queue is empty.
 * AES103 prefix: acceptance_
 */

import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { createElement } from "react";

import { QueueSurface } from "../src/surface_queue_component";
import type { CompletedItem, QueuedItem } from "../src/surface_queue_component";
import { executeMock, makeOnCancel, makeRun, makeProgress, noop, renderQueue } from "./unit_queue_test_helpers";

describe("Queue acceptance — idle to active to completed progression", () => {
  it("progresses idle → active → completed through the full render lifecycle", () => {
    const { rerender } = renderQueue({
      active: { run: null, progress: null },
      queued: [],
      completed: [],
    });

    // Idle: header and active section both reflect no run.
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    expect(screen.queryByText("PROCESSING")).not.toBeInTheDocument();

    // Active: a run is in progress with telemetry.
    rerender(
      createElement(QueueSurface, {
        active: { run: makeRun(), progress: makeProgress() },
        queued: [],
        completed: [],
        onPause: noop,
        onCancel: noop,
      }),
    );
    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("PROCESSING");
    expect(screen.getByText("42%")).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Render progress" })).toHaveAttribute("aria-valuenow", "42");
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent(/Frame 42 \/ 100/);

    // Completed: the active run ends and a completed item appears.
    const completed: CompletedItem[] = [
      { id: "c1", inputPath: "/data/input/art.psd", durationSeconds: 120, outputPath: "/data/out/art.mp4" },
    ];
    rerender(
      createElement(QueueSurface, {
        active: { run: null, progress: null },
        queued: [],
        completed,
        onPause: noop,
        onCancel: noop,
      }),
    );
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("art.psd");
    expect(section).toHaveTextContent("2:00");
    expect(within(section).getByRole("button", { name: /Download art\.psd/i })).toBeEnabled();
  });

  it("progresses active → completed without re-entering idle (single-step)", () => {
    const { rerender } = renderQueue({
      active: { run: makeRun({ run_id: "r2" }), progress: makeProgress({ run_id: "r2" }) },
      queued: [],
      completed: [],
    });
    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(within(screen.getByRole("region", { name: "Active processing" })).getByText("art.psd")).toBeInTheDocument();

    const completed: CompletedItem[] = [
      { id: "c2", inputPath: "/data/input/art.psd", durationSeconds: 60, outputPath: "/data/out/art.mp4" },
    ];
    rerender(
      createElement(QueueSurface, {
        active: { run: null, progress: null },
        queued: [],
        completed,
        onPause: noop,
        onCancel: noop,
      }),
    );
    // Active region reverts to the idle placeholder; the only "art.psd" now lives in the completed section.
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("art.psd");
    expect(within(section).getByRole("button", { name: /Download art\.psd/i })).toBeEnabled();
  });
});

describe("Queue acceptance — cancel gate requires matching runId", () => {
  it("invokes onCancel with the active runId on Cancel click", async () => {
    const onCancel = vi.fn();
    const activeRun = makeRun({ run_id: "r1" });

    renderQueue({
      active: { run: activeRun, progress: makeProgress({ run_id: "r1" }) },
      onCancel,
    });

    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(onCancel).toHaveBeenCalledWith("r1");
  });

  it("executes cancel through the UI when the guarded runId matches the active run", async () => {
    const execute = executeMock();
    const activeRun = makeRun({ run_id: "r1" });

    renderQueue({
      active: { run: activeRun, progress: makeProgress({ run_id: "r1" }) },
      onCancel: makeOnCancel(execute, activeRun),
    });

    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledTimes(1);
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });
  });

  it("does not execute cancel through the UI when the guarded runId is stale", async () => {
    const execute = executeMock();
    const activeRun = makeRun({ run_id: "r2" });

    // Guard keyed to a stale runId ("r1") while the active run is "r2".
    renderQueue({
      active: { run: activeRun, progress: makeProgress({ run_id: "r2" }) },
      onCancel: makeOnCancel(execute, makeRun({ run_id: "r1" })),
    });

    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).not.toHaveBeenCalled();
  });

  it("re-gates cancel across active-run changes through the slot", async () => {
    const execute = executeMock();

    // Active run r1: cancel click passes the gate.
    const { rerender } = renderQueue({
      active: { run: makeRun({ run_id: "r1" }), progress: makeProgress({ run_id: "r1" }) },
      onCancel: makeOnCancel(execute, makeRun({ run_id: "r1" })),
    });
    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledTimes(1);

    // Active run advances to r2; re-render with the new run and new gate.
    execute.mockClear();
    rerender(
      createElement(QueueSurface, {
        active: { run: makeRun({ run_id: "r2" }), progress: makeProgress({ run_id: "r2" }) },
        queued: [],
        completed: [],
        onPause: noop,
        onCancel: makeOnCancel(execute, makeRun({ run_id: "r2" })),
      }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledTimes(1);
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });
  });
});

describe("Queue acceptance — pause UI", () => {
  it("invokes onPause with the active runId on Pause click", async () => {
    const onPause = vi.fn();
    const activeRun = makeRun({ run_id: "r1" });

    renderQueue({
      active: { run: activeRun, progress: makeProgress({ run_id: "r1" }) },
      onPause,
    });

    await userEvent.click(screen.getByRole("button", { name: "Pause render" }));
    expect(onPause).toHaveBeenCalledTimes(1);
    expect(onPause).toHaveBeenCalledWith("r1");
  });
});

describe("Queue acceptance — placeholder states when empty", () => {
  it("renders all three placeholder states simultaneously when the queue is fully empty", () => {
    renderQueue();

    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    expect(screen.getByRole("region", { name: "Queued renders" })).toHaveTextContent("No queued renders");
    expect(screen.getByRole("region", { name: "Completed renders" })).toHaveTextContent("No completed renders");
    expect(screen.queryByText("PROCESSING")).not.toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });

  it("shows queued placeholder while a completed item exists", () => {
    const completed: CompletedItem[] = [
      { id: "c1", inputPath: "/data/input/done.psd", durationSeconds: 30, outputPath: "/data/out/done.mp4" },
    ];
    renderQueue({
      active: { run: null, progress: null },
      queued: [],
      completed,
    });

    expect(screen.getByRole("region", { name: "Queued renders" })).toHaveTextContent("No queued renders");
    expect(screen.getByRole("region", { name: "Completed renders" })).toHaveTextContent("done.psd");
  });

  it("shows active placeholder while a queued item exists", () => {
    const queued: QueuedItem[] = [{ id: "q1", inputPath: "/data/input/pending.psd", position: 1 }];
    renderQueue({
      active: { run: null, progress: null },
      queued,
      completed: [],
    });

    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    expect(screen.getByRole("region", { name: "Queued renders" })).toHaveTextContent("pending.psd");
    expect(screen.getByText("01")).toBeInTheDocument();
  });
});
