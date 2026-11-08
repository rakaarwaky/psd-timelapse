/**
 * Integration tests for QueueSurface: composes header + active/queued/completed sections,
 * slots wired, and DashboardSnapshot props flow from the composition root.
 * AES103 prefix: integration_
 */

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { createElement } from "react";

import type { IDashboardAggregate } from "../../shared/api/contract_dashboard_aggregate";
import type { ProgressSnapshot, RunHandle } from "../../shared/api/taxonomy_shared_api_vo";
import { App } from "../../shell/surfaces/surface_shell_layout";
import { QueueSurface } from "../src/surface_queue_component";

function makeRun(overrides: Partial<RunHandle> = {}): RunHandle {
  return { run_id: "r1", state: "compositing", input_path: "/data/input/art.psd", ...overrides };
}

function makeProgress(overrides: Partial<ProgressSnapshot> = {}): ProgressSnapshot {
  return { run_id: "r1", stage: "compositing", current: 42, total: 100, percent: 42, message: "compositing layer 42", ...overrides };
}

function renderQueue(props: {
  active: { run: RunHandle | null; progress: ProgressSnapshot | null };
  queued: { id: string; inputPath: string; position: number }[];
  completed: { id: string; inputPath: string; durationSeconds: number; outputPath?: string }[];
  onPause?: (runId: string) => void;
  onCancel?: (runId: string) => void;
}) {
  const fullProps = {
    active: props.active,
    queued: props.queued,
    completed: props.completed,
    onPause: props.onPause ?? (() => {}),
    onCancel: props.onCancel ?? (() => {}),
  };
  return render(createElement(QueueSurface, fullProps));
}

describe("QueueSurface integration — layout composition", () => {
  it("renders header + active/queued/completed sections from props", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress() },
      queued: [{ id: "q1", inputPath: "/data/input/first.psd", position: 1 }],
      completed: [{ id: "c1", inputPath: "/data/input/done.psd", durationSeconds: 120, outputPath: "/data/out/done.mp4" }],
    });

    expect(screen.getByRole("region", { name: "Active processing" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Queued renders" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Completed renders" })).toBeInTheDocument();
  });

  it("displays active run, queued item, and completed download together", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress() },
      queued: [{ id: "q1", inputPath: "/data/input/first.psd", position: 1 }],
      completed: [{ id: "c1", inputPath: "/data/input/done.psd", durationSeconds: 120, outputPath: "/data/out/done.mp4" }],
    });

    expect(screen.getByText("art.psd")).toBeInTheDocument();
    expect(screen.getByText("first.psd")).toBeInTheDocument();
    expect(screen.getByText("done.psd")).toBeInTheDocument();
    // S5: header active count
    expect(screen.getByText("1 Active")).toBeInTheDocument();
    // S5: progress telemetry
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent(/Frame 42 \/ 100/);
    expect(screen.getByText("42%")).toBeInTheDocument();
    // S5: queued position badge
    expect(screen.getByText("01")).toBeInTheDocument();
    // S5: completed duration
    expect(screen.getByText("2:00")).toBeInTheDocument();
    // S5: download button present
    expect(screen.getByRole("button", { name: /Download done\.psd/i })).toBeInTheDocument();
  });

  it("renders idle placeholders when queue is empty", () => {
    renderQueue({ active: { run: null, progress: null }, queued: [], completed: [] });

    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    expect(screen.getByRole("region", { name: "Queued renders" })).toHaveTextContent("No queued renders");
    expect(screen.getByRole("region", { name: "Completed renders" })).toHaveTextContent("No completed renders");
  });

  // S7: active run with null progress renders processing card with default 0% and filename
  it("renders active run with null progress at 0% without crashing", () => {
    renderQueue({ active: { run: makeRun(), progress: null }, queued: [], completed: [] });

    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("PROCESSING");
    expect(section).toHaveTextContent("art.psd");
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "0");
    expect(screen.getByText("0%")).toBeInTheDocument();
  });

  // S8: dynamic updates idle -> active -> idle
  it("transitions header and active section when props change idle to active to idle", () => {
    const { rerender } = renderQueue({
      active: { run: null, progress: null },
      queued: [],
      completed: [],
    });
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");

    rerender(
      createElement(QueueSurface, {
        active: { run: makeRun(), progress: makeProgress() },
        queued: [],
        completed: [],
        onPause: () => {},
        onCancel: () => {},
      }),
    );
    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(screen.getByText("art.psd")).toBeInTheDocument();

    rerender(
      createElement(QueueSurface, {
        active: { run: null, progress: null },
        queued: [],
        completed: [],
        onPause: () => {},
        onCancel: () => {},
      }),
    );
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.queryByText("art.psd")).not.toBeInTheDocument();
  });
});

// B3: callback wiring onPause/onCancel -> cancel / execute({operation:"cancel"})
describe("QueueSurface integration — callback wiring", () => {
  it("invokes execute({ operation: 'cancel' }) when Pause or Cancel is clicked", async () => {
    const execute = vi.fn((_req: { operation: string }) => ({ ok: true, state: null, error: null }));
    const ctrl = { run: { run_id: "r42" }, execute } as unknown as IDashboardAggregate;

    render(createElement(QueueSurface, {
      active: { run: makeRun({ run_id: "r42" }), progress: makeProgress() },
      queued: [],
      completed: [],
      onPause: () => void ctrl.execute({ operation: "cancel" }),
      onCancel: (runId: string) => {
        if (ctrl.run && runId === ctrl.run.run_id) {
          void ctrl.execute({ operation: "cancel" });
        }
      },
    }));

    await userEvent.click(screen.getByRole("button", { name: "Pause render" }));
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });

    execute.mockClear();
    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });
  });

  it("does not cancel when cancel runId does not match active run", async () => {
    const execute = vi.fn((_req: { operation: string }) => ({ ok: true, state: null, error: null }));
    const ctrl = { run: { run_id: "r42" }, execute } as unknown as IDashboardAggregate;

    render(createElement(QueueSurface, {
      active: { run: makeRun({ run_id: "r42" }), progress: makeProgress() },
      queued: [],
      completed: [],
      onPause: () => void ctrl.execute({ operation: "cancel" }),
      onCancel: (runId: string) => {
        if (ctrl.run && runId === ctrl.run.run_id) {
          void ctrl.execute({ operation: "cancel" });
        }
      },
    }));

    await userEvent.click(screen.getByRole("button", { name: "Cancel render" }));
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });

    execute.mockClear();
    // Mismatched runId must not cancel
    const onCancelMismatch = (runId: string) => {
      if (ctrl.run && runId === ctrl.run.run_id) {
        void ctrl.execute({ operation: "cancel" });
      }
    };
    onCancelMismatch("r99");
    expect(execute).not.toHaveBeenCalled();
  });
});

// S4: slot wiring — render App with queueSlot populated alongside neighbor slots
describe("QueueSurface integration — App slot composition", () => {
  it("renders QueueSurface in queueSlot alongside existing slots", () => {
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
          active: { run: makeRun(), progress: makeProgress() },
          queued: [],
          completed: [],
          onPause: () => {},
          onCancel: () => {},
        }),
      }),
    );

    expect(screen.getByText("PSD Timelapse — Web UI")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Active processing" })).toBeInTheDocument();
    expect(screen.getByText("art.psd")).toBeInTheDocument();
    // Existing slots remain present alongside queueSlot (S6)
    expect(document.getElementById("status")).toBeInTheDocument();
  });
});
