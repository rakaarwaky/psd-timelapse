/**
 * Unit tests for QueueSurface: renders active/queued/completed sections from props.
 * AES103 prefix: unit_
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

describe("QueueSurface — active section", () => {
  it("renders idle placeholder when no active run", () => {
    renderQueue();
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("No active render");
  });

  it("renders active run with processing chip and filename", () => {
    renderQueue({ active: { run: makeRun(), progress: null } });
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("PROCESSING");
    expect(section).toHaveTextContent("art.psd");
  });

  it("renders progress bar with ARIA attributes from snapshot", () => {
    renderQueue({ active: { run: makeRun(), progress: makeProgress() } });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "42");
    expect(bar).toHaveAttribute("aria-valuemin", "0");
    expect(bar).toHaveAttribute("aria-valuemax", "100");
    expect(bar).toHaveAttribute("aria-valuetext", "42%: compositing layer 42");
  });

  it("renders frame telemetry from progress snapshot", () => {
    renderQueue({ active: { run: makeRun(), progress: makeProgress() } });
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("Frame 42 / 100");
    expect(section).toHaveTextContent("compositing layer 42");
  });

  it("clamps progress percent to 0–100", () => {
    renderQueue({ active: { run: makeRun(), progress: makeProgress({ percent: 150 }) } });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "100");
  });
});

describe("QueueSurface — queued section", () => {
  it("renders empty placeholder when no queued items", () => {
    renderQueue();
    const section = screen.getByRole("region", { name: "Queued renders" });
    expect(section).toHaveTextContent("No queued renders");
  });

  it("renders queued items with position and filename", () => {
    const queued: QueuedItem[] = [
      { id: "q1", inputPath: "/data/input/first.psd", position: 1 },
      { id: "q2", inputPath: "/data/input/second.psd", position: 2, sizeBytes: 5242880 },
    ];
    renderQueue({ queued });
    const section = screen.getByRole("region", { name: "Queued renders" });
    expect(section).toHaveTextContent("01");
    expect(section).toHaveTextContent("first.psd");
    expect(section).toHaveTextContent("02");
    expect(section).toHaveTextContent("second.psd");
    expect(section).toHaveTextContent("5.0 MiB");
  });
});

describe("QueueSurface — completed section", () => {
  it("renders empty placeholder when no completed items", () => {
    renderQueue();
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("No completed renders");
  });

  it("renders completed items with filename and duration", () => {
    const completed: CompletedItem[] = [
      { id: "c1", inputPath: "/data/input/done.psd", durationSeconds: 125, outputPath: "/data/out/done.mp4", sizeBytes: 10485760 },
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("done.psd");
    expect(section).toHaveTextContent("2:05");
    expect(section).toHaveTextContent("10.0 MiB");
  });

  it("disables Download button when outputPath is undefined", () => {
    const completed: CompletedItem[] = [
      { id: "c1", inputPath: "/data/input/fail.psd", durationSeconds: 30 },
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const btn = within(section).getByRole("button", { name: /Download fail\.psd/i });
    expect(btn).toBeDisabled();
  });

  it("enables Download button when outputPath is provided", () => {
    const completed: CompletedItem[] = [
      { id: "c1", inputPath: "/data/input/ok.psd", durationSeconds: 60, outputPath: "/data/out/ok.mp4" },
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const btn = within(section).getByRole("button", { name: /Download ok\.psd/i });
    expect(btn).toBeEnabled();
  });
});

describe("QueueSurface — action callbacks", () => {
  it("invokes onPause with runId when Pause is clicked", async () => {
    const onPause = vi.fn();
    renderQueue({ active: { run: makeRun({ run_id: "r42" }), progress: makeProgress() }, onPause });
    const btn = screen.getByRole("button", { name: "Pause render" });
    await userEvent.click(btn);
    expect(onPause).toHaveBeenCalledWith("r42");
  });

  it("invokes onCancel with runId when Cancel is clicked", async () => {
    const onCancel = vi.fn();
    renderQueue({ active: { run: makeRun({ run_id: "r42" }), progress: makeProgress() }, onCancel });
    const btn = screen.getByRole("button", { name: "Cancel render" });
    await userEvent.click(btn);
    expect(onCancel).toHaveBeenCalledWith("r42");
  });
});

describe("QueueSurface — ARIA labels", () => {
  it("uses default ARIA labels when none provided", () => {
    renderQueue();
    expect(screen.getByRole("region", { name: "Active processing" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Queued renders" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Completed renders" })).toBeInTheDocument();
  });

  it("uses custom ARIA labels when provided", () => {
    renderQueue({
      ariaLabelActive: "Custom active",
      ariaLabelQueued: "Custom queued",
      ariaLabelCompleted: "Custom completed",
    });
    expect(screen.getByRole("region", { name: "Custom active" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Custom queued" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Custom completed" })).toBeInTheDocument();
  });
});

describe("QueueSurface — header", () => {
  it("shows active count when a run is active", () => {
    renderQueue({ active: { run: makeRun(), progress: null } });
    expect(screen.getByText("1 Active")).toBeInTheDocument();
  });

  it("shows Idle when no run is active", () => {
    renderQueue();
    expect(screen.getByText("Idle")).toBeInTheDocument();
  });
});
