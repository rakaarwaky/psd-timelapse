/**
 * Acceptance tests for the queue render flow: idle → active → completed
 * state progression, the cancel gate (runId must match the active run),
 * and placeholder states when the queue is empty.
 * AES103 prefix: acceptance_
 */

import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { createElement } from "react";

import type { ProgressSnapshot, RunHandle } from "../../shared/api/taxonomy_shared_api_vo";
import { QueueSurface } from "../src/surface_queue_component";
import type { CompletedItem, QueuedItem, QueueSurfaceProps } from "../src/surface_queue_component";

function makeRun(overrides: Partial<RunHandle> = {}): RunHandle {
  return { run_id: "r1", state: "compositing", input_path: "/data/input/art.psd", ...overrides };
}

function makeProgress(overrides: Partial<ProgressSnapshot> = {}): ProgressSnapshot {
  return { run_id: "r1", stage: "compositing", current: 42, total: 100, percent: 42, message: "compositing layer 42", ...overrides };
}

function noop() {}

function renderQueue(overrides: Partial<QueueSurfaceProps> = {}) {
  const props: QueueSurfaceProps = {
    active: { run: null, progress: null },
    queued: [],
    completed: [],
    onPause: noop,
    onCancel: noop,
    ...overrides,
  };
  return render(createElement(QueueSurface, props));
}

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
  it("executes cancel only when the callback runId matches the active run", async () => {
    const execute = vi.fn(() => ({ ok: true, state: null, error: null }));
    const activeRun = makeRun({ run_id: "r1" });

    renderQueue({
      active: { run: activeRun, progress: makeProgress({ run_id: "r1" }) },
      onCancel: (runId: string) => {
        if (runId === activeRun.run_id) {
          void execute({ operation: "cancel" });
        }
      },
    });

    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledTimes(1);
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });
  });

  it("does not execute cancel when the guarded runId differs from the active run", () => {
    const execute = vi.fn(() => ({ ok: true, state: null, error: null }));
    const activeRun = makeRun({ run_id: "r1" });

    // Simulate the consumer's guard with a stale runId — cancel must not fire.
    const onCancel = (runId: string) => {
      if (runId === activeRun.run_id) {
        void execute({ operation: "cancel" });
      }
    };
    onCancel("r99");
    expect(execute).not.toHaveBeenCalled();

    // The matching runId passes the gate.
    onCancel("r1");
    expect(execute).toHaveBeenCalledTimes(1);
  });

  it("re-gates after the active run changes to a new runId", async () => {
    const execute = vi.fn(() => ({ ok: true, state: null, error: null }));

    const makeOnCancel = (activeRun: RunHandle) => (runId: string) => {
      if (runId === activeRun.run_id) {
        void execute({ operation: "cancel" });
      }
    };

    // Active run r1: cancel click passes the gate.
    const { rerender } = renderQueue({
      active: { run: makeRun({ run_id: "r1" }), progress: makeProgress({ run_id: "r1" }) },
      onCancel: makeOnCancel(makeRun({ run_id: "r1" })),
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
        onCancel: makeOnCancel(makeRun({ run_id: "r2" })),
      }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledTimes(1);
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });

    // A stale runId against the r2 gate is rejected.
    execute.mockClear();
    makeOnCancel(makeRun({ run_id: "r2" }))("r1");
    expect(execute).not.toHaveBeenCalled();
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
