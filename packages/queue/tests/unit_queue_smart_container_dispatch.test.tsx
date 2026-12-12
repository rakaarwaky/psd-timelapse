/**
 * Regression tests for root_web_smart_container smart containers after the
 * client aggregate refactor to a single `execute(...)` dispatch entry point.
 *
 * Covers: QueueContainer calls `execute({ operation: "list_completed_runs" })`
 * instead of the removed `client.listCompletedRuns()` (fixes white screen).
 * AES103 prefix: unit_
 */

import {
  act,
  fireEvent,
  render,
  waitFor,
  screen,
} from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import type { ReactElement } from "react";

import { ClientProvider } from "../../shell/src/surface_client_hook";
import { QueueContainer } from "../../root_web_queue_container";
import { loadActiveRun, loadQueuedRuns } from "../../root_run_container";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate";

function renderWithClient(ui: ReactElement, client: IClientAggregate | null) {
  if (client === null) return render(ui);
  return render(<ClientProvider client={client}>{ui}</ClientProvider>);
}

function makeClient(
  overrides: Partial<IClientAggregate> = {},
): IClientAggregate {
  return {
    execute: vi.fn(async (input: { operation: string }) => {
      if (input.operation === "list_completed_runs") {
        return { operation: "list_completed_runs", completedRuns: [] };
      }
      return { operation: input.operation };
    }),
    ...overrides,
  } as unknown as IClientAggregate;
}

describe("QueueContainer — client aggregate dispatch", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("calls execute('list_completed_runs'), not client.listCompletedRuns", async () => {
    const client = makeClient() as IClientAggregate;
    const execSpy = vi.spyOn(client, "execute");
    renderWithClient(<QueueContainer />, client);

    await waitFor(() => {
      expect(execSpy).toHaveBeenCalledWith(
        expect.objectContaining({ operation: "list_completed_runs" }),
      );
    });

    // The removed direct method must NOT be invoked.
    expect((client as any).listCompletedRuns).not.toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// handleAddPsd idle/busy dispatch + queued promotion (merged plan Items 2+3)
// ---------------------------------------------------------------------------

type ExecuteInput = { operation: string; [key: string]: unknown };

function makeQueueClient(options: {
  startCalls?: string[];
  watchCallbacks?: Array<{
    onComplete?: (meta: {
      available: boolean;
      video_path: string | null;
      size_bytes: number | null;
      state: string;
    }) => void;
  }>;
}): IClientAggregate {
  return {
    execute: vi.fn(async (input: ExecuteInput) => {
      switch (input.operation) {
        case "upload_file":
          return {
            uploadPath: { value: `/uploads/${(input.file as File).name}` },
          };
        case "start_render":
          options.startCalls?.push(
            (input.inputPath as { value: string }).value,
          );
          return {
            handle: { runId: { value: `run-${options.startCalls!.length}` } },
          };
        case "watch_progress":
          options.watchCallbacks?.push(input as never);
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

function addPsdFile(name: string): void {
  const input = screen.getByTestId("pt-queue-add-input") as HTMLInputElement;
  Object.defineProperty(input, "files", {
    value: [new File(["psd"], name, { type: "image/vnd.adobe.photoshop" })],
    configurable: true,
  });
  fireEvent.change(input);
}

describe("QueueContainer — handleAddPsd dispatch (Item 2 PR 6)", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("idle path: upload → startRender → persistActiveRun → active row renders immediately", async () => {
    const startCalls: string[] = [];
    const client = makeQueueClient({ startCalls });
    renderWithClient(<QueueContainer />, client);

    addPsdFile("a.psd");
    await waitFor(() => expect(startCalls).toEqual(["/uploads/a.psd"]));

    expect(loadActiveRun()).toEqual({
      runId: "run-1",
      inputPath: "/uploads/a.psd",
    });
    expect(
      await screen.findByRole("heading", { name: "a.psd" }),
    ).toBeInTheDocument();
  });

  it("busy path: second Add PSD enqueues without startRender or activeRun change", async () => {
    const startCalls: string[] = [];
    const client = makeQueueClient({ startCalls });
    renderWithClient(<QueueContainer />, client);

    addPsdFile("a.psd");
    await waitFor(() => expect(startCalls).toEqual(["/uploads/a.psd"]));

    addPsdFile("b.psd");
    await waitFor(() =>
      expect(loadQueuedRuns().map((r) => r.inputPath)).toEqual([
        "/uploads/b.psd",
      ]),
    );
    // No second render started; the active run is untouched.
    await waitFor(() => expect(screen.getByText("b.psd")).toBeInTheDocument());
    expect(startCalls).toEqual(["/uploads/a.psd"]);
    expect(loadActiveRun()).toEqual({
      runId: "run-1",
      inputPath: "/uploads/a.psd",
    });
    expect(screen.getByRole("heading", { name: "a.psd" })).toBeInTheDocument();
  });

  it("empty-path guard: non-.psd files return early without uploadFile", async () => {
    const startCalls: string[] = [];
    const client = makeQueueClient({ startCalls });
    renderWithClient(<QueueContainer />, client);

    addPsdFile("notes.txt");
    await act(async () => {});
    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "upload_file" }),
    );
    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "start_render" }),
    );
    expect(loadQueuedRuns()).toEqual([]);
    expect(loadActiveRun()).toBeNull();
    expect(screen.getByText("No active render.")).toBeInTheDocument();
  });

  it("onComplete promotes the queued head: startRender → persistActiveRun → queued drains", async () => {
    const startCalls: string[] = [];
    const watchCallbacks: Array<{
      onComplete?: (meta: {
        available: boolean;
        video_path: string | null;
        size_bytes: number | null;
        state: string;
      }) => void;
    }> = [];
    const client = makeQueueClient({ startCalls, watchCallbacks });
    renderWithClient(<QueueContainer />, client);

    addPsdFile("a.psd");
    await waitFor(() => expect(startCalls).toEqual(["/uploads/a.psd"]));
    addPsdFile("b.psd");
    await waitFor(() => expect(loadQueuedRuns()).toHaveLength(1));

    act(() => {
      watchCallbacks[0]!.onComplete?.({
        available: true,
        video_path: "/out/a.mp4",
        size_bytes: 1234,
        state: "completed",
      });
    });

    await waitFor(() =>
      expect(startCalls).toEqual(["/uploads/a.psd", "/uploads/b.psd"]),
    );
    expect(loadActiveRun()).toEqual({
      runId: "run-2",
      inputPath: "/uploads/b.psd",
    });
    expect(loadQueuedRuns()).toEqual([]);
    expect(screen.getByRole("heading", { name: "b.psd" })).toBeInTheDocument();
    // The completed run commits with the real server outputPath (Item 3 PR 8).
    await waitFor(() => {
      const stored = JSON.parse(localStorage.getItem("pt-completed-runs")!);
      expect(
        stored.some(
          (c: { id: string; outputPath?: string }) =>
            c.id === "run-1" && c.outputPath === "/out/a.mp4",
        ),
      ).toBe(true);
    });
  });

  it("queued-row remove drops the record from pt-queued-runs", async () => {
    const startCalls: string[] = [];
    const client = makeQueueClient({ startCalls });
    renderWithClient(<QueueContainer />, client);

    addPsdFile("a.psd");
    await waitFor(() => expect(startCalls).toEqual(["/uploads/a.psd"]));
    addPsdFile("b.psd");
    await waitFor(() => expect(loadQueuedRuns()).toHaveLength(1));

    fireEvent.click(
      await screen.findByRole("button", { name: "Cancel queued item b.psd" }),
    );
    await waitFor(() => expect(loadQueuedRuns()).toEqual([]), {
      timeout: 2000,
    });
    await waitFor(() =>
      expect(screen.queryByText("b.psd")).not.toBeInTheDocument(),
    );
  });

  it("completed card view-in-gallery stores the run id and navigates to #gallery", async () => {
    const startCalls: string[] = [];
    const watchCallbacks: Array<{
      onComplete?: (meta: {
        available: boolean;
        video_path: string | null;
        size_bytes: number | null;
        state: string;
      }) => void;
    }> = [];
    const client = makeQueueClient({ startCalls, watchCallbacks });
    renderWithClient(<QueueContainer />, client);

    addPsdFile("a.psd");
    await waitFor(() => expect(startCalls).toEqual(["/uploads/a.psd"]));
    act(() => {
      watchCallbacks[0]!.onComplete?.({
        available: true,
        video_path: "/out/a.mp4",
        size_bytes: 1234,
        state: "completed",
      });
    });

    const viewBtn = await screen.findByTestId("pt-queue-done-view");
    fireEvent.click(viewBtn);
    expect(sessionStorage.getItem("gallery:selectedRunId")).toBe("run-1");
    expect(window.location.hash).toBe("#gallery");
  });
});
