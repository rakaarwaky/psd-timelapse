import { createElement } from "react";
import { render } from "@testing-library/react";
import { vi } from "vitest";

import type {
  ProgressSnapshot,
  QueuedItem,
  RunHandle,
  CompletedItem,
} from "../src/surface_queue_component";
import { QueueSurface } from "../src/surface_queue_component";
import type { QueueSurfaceProps } from "../src/surface_queue_component";

export function makeRun(overrides: Partial<RunHandle> = {}): RunHandle {
  return {
    run_id: "r1",
    state: "compositing",
    input_path: "/data/input/art.psd",
    ...overrides,
  };
}

export function makeProgress(
  overrides: Partial<ProgressSnapshot> = {},
): ProgressSnapshot {
  return {
    run_id: "r1",
    stage: "compositing",
    current: 42,
    total: 100,
    percent: 42,
    message: "compositing layer 42",
    ...overrides,
  };
}

export function makeCompletedItem(
  overrides: Partial<CompletedItem> = {},
): CompletedItem {
  return {
    id: "c1",
    inputPath: "/data/input/ok.psd",
    durationSeconds: 60,
    outputPath: "/data/out/ok.mp4",
    ...overrides,
  };
}

export function makeQueuedItem(
  overrides: Partial<QueuedItem> = {},
): QueuedItem {
  return {
    id: "q1",
    inputPath: "/data/input/pending.psd",
    sizeBytes: 2048,
    position: 1,
    ...overrides,
  };
}

export function noop() {}

export function executeMock() {
  return vi.fn((_req: { operation: string }) => ({
    ok: true,
    state: null,
    error: null,
  }));
}

export function makeOnCancel(
  execute: ReturnType<typeof executeMock>,
  activeRun: { run_id: string },
) {
  return (runId: string) => {
    if (runId === activeRun.run_id) {
      void execute({ operation: "cancel" });
    }
  };
}

export function renderQueue(overrides: Partial<QueueSurfaceProps> = {}) {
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
