/**
 * E2E tests for QueueSurface full render-queue flows: active → completed
 * transitions, pause/cancel callbacks, queued item ordering, download
 * enable/disable.
 * AES103 prefix: e2e_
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
import { ClientProvider } from "../../shell/src/surface_client_hook";
import { QueueContainer } from "../../root_web_queue_container";
import { loadActiveRun, loadQueuedRuns } from "../../root_run_container";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate";
import {
  executeMock,
  makeOnCancel,
  makeRun,
  makeProgress,
  noop,
  renderQueue,
} from "./unit_queue_test_helpers";

describe("QueueSurface e2e — active to completed transition", () => {
  it("transitions from active run to completed list with download enabled", () => {
    const { rerender } = renderQueue({
      active: { run: makeRun(), progress: makeProgress() },
      queued: [],
      completed: [],
    });

    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toHaveTextContent("PROCESSING");
    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toHaveTextContent("No completed renders");

    const completed: CompletedItem[] = [
      {
        id: "c1",
        inputPath: "/data/input/art.psd",
        durationSeconds: 120,
        outputPath: "/data/out/art.mp4",
        sizeBytes: 5242880,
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

  it("completes with missing outputPath leaving download disabled", () => {
    const completed: CompletedItem[] = [
      { id: "c2", inputPath: "/data/input/fail.psd", durationSeconds: 45 },
    ];
    renderQueue({
      active: { run: null, progress: null },
      queued: [],
      completed,
    });

    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("fail.psd");
    expect(
      within(section).getByRole("button", { name: /Download fail\.psd/i }),
    ).toBeDisabled();
  });
});

describe("QueueSurface e2e — pause and cancel callbacks", () => {
  it("invokes onPause with the active runId on Pause click", async () => {
    const onPause = vi.fn();
    renderQueue({
      active: {
        run: makeRun({ run_id: "r99" }),
        progress: makeProgress({ run_id: "r99" }),
      },
      onPause,
    });

    await userEvent.click(screen.getByRole("button", { name: "Pause render" }));
    expect(onPause).toHaveBeenCalledTimes(1);
    expect(onPause).toHaveBeenCalledWith("r99");
  });

  it("invokes onCancel with the active runId on Cancel click", async () => {
    const onCancel = vi.fn();
    renderQueue({
      active: {
        run: makeRun({ run_id: "r77" }),
        progress: makeProgress({ run_id: "r77" }),
      },
      onCancel,
    });

    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(onCancel).toHaveBeenCalledWith("r77");
  });

  it("invokes both pause and cancel sequentially with correct arguments", async () => {
    const onPause = vi.fn();
    const onCancel = vi.fn();
    renderQueue({
      active: {
        run: makeRun({ run_id: "r55" }),
        progress: makeProgress({ run_id: "r55" }),
      },
      onPause,
      onCancel,
    });

    await userEvent.click(screen.getByRole("button", { name: "Pause render" }));
    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );

    expect(onPause).toHaveBeenCalledWith("r55");
    expect(onCancel).toHaveBeenCalledWith("r55");
    expect(onPause).toHaveBeenCalledTimes(1);
    expect(onCancel).toHaveBeenCalledTimes(1);
  });
});

describe("QueueSurface e2e — queued item ordering", () => {
  it("renders queued items in stable position order with badges and filenames", () => {
    const queued: QueuedItem[] = [
      { id: "q1", inputPath: "/data/input/first.psd", position: 1 },
      {
        id: "q2",
        inputPath: "/data/input/second.psd",
        position: 2,
        sizeBytes: 5242880,
      },
      { id: "q3", inputPath: "/data/input/third.psd", position: 3 },
    ];
    renderQueue({ queued });

    const section = screen.getByRole("region", { name: "Queued renders" });
    expect(section).toHaveTextContent("01");
    expect(section).toHaveTextContent("first.psd");
    expect(section).toHaveTextContent("02");
    expect(section).toHaveTextContent("second.psd");
    expect(section).toHaveTextContent("5.0 MiB");
    expect(section).toHaveTextContent("03");
    expect(section).toHaveTextContent("third.psd");
  });

  it("shows queued placeholder when list is empty and populated list when items arrive", () => {
    const { rerender } = renderQueue({ queued: [] });

    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toHaveTextContent("No queued renders");

    const queued: QueuedItem[] = [
      { id: "q1", inputPath: "/data/input/only.psd", position: 1 },
    ];
    rerender(
      createElement(QueueSurface, {
        active: { run: null, progress: null },
        queued,
        completed: [],
        onPause: noop,
        onCancel: noop,
      }),
    );

    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toHaveTextContent("only.psd");
    expect(screen.getByText("01")).toBeInTheDocument();
  });
});

describe("QueueSurface e2e — standalone mount", () => {
  it("renders all sections with active run", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress() },
      queued: [],
      completed: [],
    });

    expect(screen.getByText("1 Active")).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toBeInTheDocument();
  });

  it("cancel is gated by runId match across active-run changes", async () => {
    const execute = executeMock();
    const activeRun = makeRun({ run_id: "r42" });

    const { rerender } = renderQueue({
      active: { run: activeRun, progress: makeProgress({ run_id: "r42" }) },
      onPause: (_runId: string) => void execute({ operation: "pause" }),
      onCancel: makeOnCancel(execute, activeRun),
    });

    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });

    execute.mockClear();
    await userEvent.click(screen.getByRole("button", { name: "Pause render" }));
    expect(execute).toHaveBeenCalledWith({ operation: "pause" });

    // Rerender with a different active run; cancel must be guarded by runId match.
    const newRun = makeRun({ run_id: "r43" });
    rerender(
      createElement(QueueSurface, {
        active: { run: newRun, progress: makeProgress({ run_id: "r43" }) },
        queued: [],
        completed: [],
        onPause: (_runId: string) => void execute({ operation: "pause" }),
        onCancel: makeOnCancel(execute, newRun),
      }),
    );

    execute.mockClear();
    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
    expect(execute).toHaveBeenCalledTimes(1);
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });

    // Re-render with a stale-guarded callback keyed to the old runId; clicking
    // Cancel (which passes the current runId "r43") must not fire execute.
    execute.mockClear();
    rerender(
      createElement(QueueSurface, {
        active: { run: newRun, progress: makeProgress({ run_id: "r43" }) },
        queued: [],
        completed: [],
        onPause: (_runId: string) => void execute({ operation: "pause" }),
        onCancel: makeOnCancel(execute, activeRun),
      }),
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Cancel render" }),
    );
    expect(execute).not.toHaveBeenCalled();
  });
});
// ---------------------------------------------------------------------------
// Empty-path guard through the container (merged plan Item 2 PR 7): a missing
// or non-.psd file returns early without any upload or render dispatch.
// ---------------------------------------------------------------------------

type ExecuteInput = { operation: string; [key: string]: unknown };

describe("Queue e2e — Add PSD empty-path guard through the container", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("rejects a non-.psd file without uploadFile, startRender, or queue changes", async () => {
    const execute = vi.fn(async (input: ExecuteInput) => {
      if (input.operation === "list_completed_runs")
        return { completedRuns: [] };
      if (input.operation === "upload_file") {
        return {
          uploadPath: { value: `/uploads/${(input.file as File).name}` },
        };
      }
      if (input.operation === "start_render") {
        return { handle: { runId: { value: "run-x" } } };
      }
      if (input.operation === "watch_progress")
        return { unsubscribe: () => undefined };
      return {};
    });

    render(
      <ClientProvider client={{ execute } as unknown as IClientAggregate}>
        <QueueContainer />
      </ClientProvider>,
    );
    await waitFor(() =>
      expect(execute).toHaveBeenCalledWith(
        expect.objectContaining({ operation: "list_completed_runs" }),
      ),
    );
    execute.mockClear();

    const input = screen.getByTestId("pt-queue-add-input") as HTMLInputElement;
    Object.defineProperty(input, "files", {
      value: [new File(["text"], "notes.txt", { type: "text/plain" })],
      configurable: true,
    });
    fireEvent.change(input);
    await act(async () => {});

    expect(execute).not.toHaveBeenCalled();
    expect(loadQueuedRuns()).toEqual([]);
    expect(loadActiveRun()).toBeNull();
    expect(screen.getByText("No active render.")).toBeInTheDocument();
  });
});
