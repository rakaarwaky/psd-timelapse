/**
 * Acceptance tests for the queue render flow: idle → active → completed
 * state progression, the cancel gate (runId must match the active run),
 * and placeholder states when the queue is empty.
 * AES103 prefix: acceptance_
 */

import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { createElement } from "react";

import { QueueSurface } from "../src/surface_queue_component";
import type { CompletedItem, QueuedItem } from "../src/surface_queue_component";
import {
  executeMock,
  makeOnCancel,
  makeRun,
  makeProgress,
  noop,
  renderQueue,
} from "./unit_queue_test_helpers";
import { ClientProvider } from "../../shell/src/surface_client_hook";
import { QueueContainer } from "../../root_web_queue_container";
import { loadActiveRun, loadQueuedRuns } from "../../root_run_container";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate";

describe("Queue acceptance — idle to active to completed progression", () => {
  it("progresses idle → active → completed through the full render lifecycle", () => {
    const { rerender } = renderQueue({
      active: { run: null, progress: null },
      queued: [],
      completed: [],
    });

    // Idle: header and active section both reflect no run.
    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("No active render");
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
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("PROCESSING");
    expect(screen.getByText("42%")).toBeInTheDocument();
    expect(
      screen.getByRole("progressbar", { name: "Render progress" }),
    ).toHaveAttribute("aria-valuenow", "42");
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent(/Frame 42 \/ 100/);

    // Completed: the active run ends and a completed item appears.
    const completed: CompletedItem[] = [
      {
        id: "c1",
        inputPath: "/data/input/art.psd",
        durationSeconds: 120,
        outputPath: "/data/out/art.mp4",
      },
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
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("No active render");
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("art.psd");
    expect(section).toHaveTextContent("2:00");
    expect(
      within(section).getByRole("button", { name: /Download art\.psd/i }),
    ).toBeEnabled();
  });

  it("progresses active → completed without re-entering idle (single-step)", () => {
    const { rerender } = renderQueue({
      active: {
        run: makeRun({ run_id: "r2" }),
        progress: makeProgress({ run_id: "r2" }),
      },
      queued: [],
      completed: [],
    });
    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(
      within(
        screen.getByRole("region", { name: "Active processing" }),
      ).getByText("art.psd"),
    ).toBeInTheDocument();

    const completed: CompletedItem[] = [
      {
        id: "c2",
        inputPath: "/data/input/art.psd",
        durationSeconds: 60,
        outputPath: "/data/out/art.mp4",
      },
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
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("No active render");
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("art.psd");
    expect(
      within(section).getByRole("button", { name: /Download art\.psd/i }),
    ).toBeEnabled();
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

    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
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

    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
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

    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
    expect(execute).not.toHaveBeenCalled();
  });

  it("re-gates cancel across active-run changes through the slot", async () => {
    const execute = executeMock();

    // Active run r1: cancel click passes the gate.
    const { rerender } = renderQueue({
      active: {
        run: makeRun({ run_id: "r1" }),
        progress: makeProgress({ run_id: "r1" }),
      },
      onCancel: makeOnCancel(execute, makeRun({ run_id: "r1" })),
    });
    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
    expect(execute).toHaveBeenCalledTimes(1);

    // Active run advances to r2; re-render with the new run and new gate.
    execute.mockClear();
    rerender(
      createElement(QueueSurface, {
        active: {
          run: makeRun({ run_id: "r2" }),
          progress: makeProgress({ run_id: "r2" }),
        },
        queued: [],
        completed: [],
        onPause: noop,
        onCancel: makeOnCancel(execute, makeRun({ run_id: "r2" })),
      }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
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
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("No active render");
    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toHaveTextContent("No queued renders");
    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toHaveTextContent("No completed renders");
    expect(screen.queryByText("PROCESSING")).not.toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });

  it("shows queued placeholder while a completed item exists", () => {
    const completed: CompletedItem[] = [
      {
        id: "c1",
        inputPath: "/data/input/done.psd",
        durationSeconds: 30,
        outputPath: "/data/out/done.mp4",
      },
    ];
    renderQueue({
      active: { run: null, progress: null },
      queued: [],
      completed,
    });

    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toHaveTextContent("No queued renders");
    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toHaveTextContent("done.psd");
  });

  it("shows active placeholder while a queued item exists", () => {
    const queued: QueuedItem[] = [
      { id: "q1", inputPath: "/data/input/pending.psd", position: 1 },
    ];
    renderQueue({
      active: { run: null, progress: null },
      queued,
      completed: [],
    });

    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("No active render");
    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toHaveTextContent("pending.psd");
    expect(screen.getByText("01")).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Container-driven full flow (merged plan Item 2 PR 7): Add PSD drives the
// real QueueContainer through idle → active → queued → promotion → completed.
// ---------------------------------------------------------------------------

type ExecuteInput = { operation: string; [key: string]: unknown };

type OnComplete = (meta: {
  available: boolean;
  video_path: string | null;
  size_bytes: number | null;
  state: string;
}) => void;

function makeFlowClient(options: {
  startCalls: string[];
  watchCallbacks: Array<{ onComplete?: OnComplete }>;
}): IClientAggregate {
  return {
    execute: vi.fn(async (input: ExecuteInput) => {
      switch (input.operation) {
        case "upload_file":
          return {
            uploadPath: { value: `/uploads/${(input.file as File).name}` },
          };
        case "start_render":
          options.startCalls.push((input.inputPath as { value: string }).value);
          return {
            handle: { runId: { value: `run-${options.startCalls.length}` } },
          };
        case "watch_progress":
          options.watchCallbacks.push(input as never);
          return { unsubscribe: () => undefined };
        case "list_completed_runs":
          return { completedRuns: [] };
        case "cancel":
          return { cancelled: { value: true } };
        default:
          return {};
      }
    }),
  } as unknown as IClientAggregate;
}

function addFile(name: string): void {
  const input = screen.getByTestId("pt-queue-add-input") as HTMLInputElement;
  Object.defineProperty(input, "files", {
    value: [new File(["psd"], name, { type: "image/vnd.adobe.photoshop" })],
    configurable: true,
  });
  fireEvent.change(input);
}

describe("Queue acceptance — container-driven Add PSD full flow (Item 2 PR 7)", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  it("drives Add PSD → active row → queued card → promotion → completed card", async () => {
    const startCalls: string[] = [];
    const watchCallbacks: Array<{ onComplete?: OnComplete }> = [];
    const client = makeFlowClient({ startCalls, watchCallbacks });

    render(
      <ClientProvider client={client}>
        <QueueContainer />
      </ClientProvider>,
    );

    // First add (idle): uploads and starts render 1, active row appears.
    addFile("first.psd");
    await waitFor(() => expect(startCalls).toEqual(["/uploads/first.psd"]));
    expect(
      await screen.findByRole("heading", { name: "first.psd" }),
    ).toBeInTheDocument();
    expect(loadQueuedRuns()).toEqual([]);

    // Second add while busy: enqueued as a queued card, no second render.
    addFile("second.psd");
    await waitFor(() =>
      expect(loadQueuedRuns().map((r) => r.inputPath)).toEqual([
        "/uploads/second.psd",
      ]),
    );
    expect(await screen.findByText("second.psd")).toBeInTheDocument();
    expect(startCalls).toEqual(["/uploads/first.psd"]);
    expect(loadActiveRun()).toEqual({
      runId: "run-1",
      inputPath: "/uploads/first.psd",
    });

    // Run 1 completes: completed card commits, queued head is promoted.
    act(() => {
      watchCallbacks[0]!.onComplete?.({
        available: true,
        video_path: "/out/first.mp4",
        size_bytes: 2048,
        state: "completed",
      });
    });

    await waitFor(() =>
      expect(startCalls).toEqual(["/uploads/first.psd", "/uploads/second.psd"]),
    );
    expect(loadActiveRun()).toEqual({
      runId: "run-2",
      inputPath: "/uploads/second.psd",
    });
    expect(loadQueuedRuns()).toEqual([]);
    expect(
      await screen.findByRole("heading", { name: "second.psd" }),
    ).toBeInTheDocument();
    await waitFor(() => {
      const stored = JSON.parse(localStorage.getItem("pt-completed-runs")!);
      expect(
        stored.some(
          (c: { id: string; outputPath?: string }) =>
            c.id === "run-1" && c.outputPath === "/out/first.mp4",
        ),
      ).toBe(true);
    });

    // Run 2 completes: queue drains fully, completed card remains.
    act(() => {
      watchCallbacks[1]!.onComplete?.({
        available: true,
        video_path: "/out/second.mp4",
        size_bytes: 4096,
        state: "completed",
      });
    });

    await waitFor(() => expect(loadQueuedRuns()).toEqual([]));
    // pt-active-run survives completion by design (Studio consumes it on mount);
    // only the React active-run state clears.
    expect(loadActiveRun()).toEqual({
      runId: "run-2",
      inputPath: "/uploads/second.psd",
    });
    expect(screen.getByText("No active render.")).toBeInTheDocument();
    const completedSection = screen.getByRole("region", {
      name: "Completed renders",
    });
    expect(completedSection).toHaveTextContent("first.psd");
    expect(completedSection).toHaveTextContent("second.psd");
    await waitFor(() => {
      const stored = JSON.parse(localStorage.getItem("pt-completed-runs")!);
      expect(
        stored.some(
          (c: { id: string; outputPath?: string }) =>
            c.id === "run-2" && c.outputPath === "/out/second.mp4",
        ),
      ).toBe(true);
    });
  });
});
