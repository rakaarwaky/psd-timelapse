import { createElement } from "react";
import { render } from "@testing-library/react";
import { vi } from "vitest";

import type { ProgressSnapshot, RunHandle } from "../../shared/api/taxonomy_shared_api_vo";
import { QueueSurface } from "../src/surface_queue_component";
import type { CompletedItem, QueuedItem, QueueSurfaceProps } from "../src/surface_queue_component";

export function makeRun(overrides: Partial<RunHandle> = {}): RunHandle {
  return { run_id: "r1", state: "compositing", input_path: "/data/input/art.psd", ...overrides };
}

export function makeProgress(overrides: Partial<ProgressSnapshot> = {}): ProgressSnapshot {
  return { run_id: "r1", stage: "compositing", current: 42, total: 100, percent: 42, message: "compositing layer 42", ...overrides };
}

export function noop() {}

export function executeMock() {
  return vi.fn((_req: { operation: string }) => ({ ok: true, state: null, error: null }));
}

export function makeOnCancel(execute: ReturnType<typeof executeMock>, activeRun: { run_id: string }) {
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

// Re-exported for convenience so test files import a single module.
export type { CompletedItem, QueuedItem, QueueSurfaceProps };
