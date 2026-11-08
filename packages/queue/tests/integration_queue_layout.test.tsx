/**
 * Integration tests for QueueSurface: composes header + active/queued/completed sections,
 * slots wired, and DashboardSnapshot props flow from the composition root.
 * AES103 prefix: integration_
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { createElement } from "react";

import type { ProgressSnapshot, RunHandle } from "../../shared/api/taxonomy_shared_api_vo";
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
}) {
  const fullProps = {
    active: props.active,
    queued: props.queued,
    completed: props.completed,
    onPause: () => {},
    onCancel: () => {},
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
  });

  it("renders idle placeholders when queue is empty", () => {
    renderQueue({ active: { run: null, progress: null }, queued: [], completed: [] });

    expect(screen.getByRole("region", { name: "Active processing" })).toHaveTextContent("No active render");
    expect(screen.getByRole("region", { name: "Queued renders" })).toHaveTextContent("No queued renders");
    expect(screen.getByRole("region", { name: "Completed renders" })).toHaveTextContent("No completed renders");
  });
});
