/**
 * Unit tests for the Studio render wiring (PR-4).
 * Verifies:
 *  - Canvas RENDER button delegates to onRender with quality/resolution
 *  - Render path is gated on a valid input path (container validates)
 *  - Bottom-bar stub file removal (AES704 orphan compliance)
 *  - persistActiveRun + loadActiveRun round-trip (real helpers)
 *  - StudioContainer error paths (!client, empty serverPath, startRender rejection)
 *  - handleRender persists the run and navigates to #queue on success
 *  - StudioContainer prefills serverPath from the persisted inputPath
 *  - QueueContainer picks up a run persisted via persistActiveRun on mount
 * AES103 prefix: unit_
 */

import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import type { ReactElement } from "react";

import { ClientProvider } from "../../shell/src/surface_client_hook";
import { StudioContainer } from "../../root_web_studio_container";
import { QueueContainer } from "../../root_web_queue_container";
import {
  RUN_KEY,
  persistActiveRun,
  loadActiveRun,
} from "../../root_run_container";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate";
import { StudioCanvas } from "../src/surface_studio_canvas_component";

// ---------------------------------------------------------------------------
// Shared helpers
// ---------------------------------------------------------------------------

function renderWithClient(
  ui: ReactElement,
  client: IClientAggregate | null,
): ReturnType<typeof render> {
  if (client === null) return render(ui);
  return render(<ClientProvider client={client}>{ui}</ClientProvider>);
}

function createMockClient(
  overrides: Partial<IClientAggregate> = {},
): IClientAggregate {
  const execute = vi.fn(async (input: { operation: string }) => {
    switch (input.operation) {
      case "start_render":
        return { handle: { runId: { value: "mock-run-id" } } };
      case "list_completed_runs":
        return { completedRuns: [] };
      case "download_output":
        return { download: undefined };
      case "inspect_full":
        return { inspectFull: undefined };
      case "cancel":
        return undefined;
      case "watch_progress":
        return { unsubscribe: () => undefined };
      default:
        return {};
    }
  });
  return {
    execute,
    ...overrides,
  } as unknown as IClientAggregate;
}

// ---------------------------------------------------------------------------
// StudioCanvas tests
// ---------------------------------------------------------------------------

describe("StudioCanvas — render wiring (PR-4)", () => {
  it("delegates onRender with quality and resolution when RENDER clicked", () => {
    const onRender = vi.fn();
    render(<StudioCanvas onRender={onRender} />);

    // Default: High quality, 1080p
    const renderBtn = screen.getByRole("button", { name: /play_arrow RENDER/i });
    fireEvent.click(renderBtn);

    expect(onRender).toHaveBeenCalledTimes(1);
    expect(onRender).toHaveBeenCalledWith({ quality: "High", resolution: "1080p" });
  });

  it("passes changed quality/resolution to onRender", () => {
    const onRender = vi.fn();
    render(<StudioCanvas onRender={onRender} />);

    // Switch to Low quality
    fireEvent.click(screen.getByRole("button", { name: "Low" }));
    // Switch to 720p
    fireEvent.click(screen.getByRole("button", { name: "720p" }));

    fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));

    expect(onRender).toHaveBeenCalledWith({ quality: "Low", resolution: "720p" });
  });

  it("does not throw when onRender is undefined (passive safety)", () => {
    render(<StudioCanvas />);
    expect(() => {
      fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));
    }).not.toThrow();
  });

  it("disables RENDER button while a live run is in progress", () => {
    const onRender = vi.fn();
    render(
      <StudioCanvas
        onRender={onRender}
        runId="r1"
        progress={{ percent: 40, stage: "compositing" }}
      />,
    );

    const renderBtn = screen.getByRole("button", { name: /hourglass_empty RENDERING/i });
    expect(renderBtn).toBeDisabled();

    fireEvent.click(renderBtn);
    expect(onRender).not.toHaveBeenCalled();
  });
});

describe("StudioCanvas — render with live pipeline state", () => {
  it("shows progress notification when runId + progress are provided", () => {
    render(
      <StudioCanvas
        runId="r1"
        progress={{ percent: 42, stage: "compositing" }}
      />,
    );
    expect(screen.getByRole("status")).toHaveTextContent("Rendering timelapse");
    expect(screen.getByRole("progressbar", { name: "Render progress" })).toBeInTheDocument();
  });

  it("shows complete state at 100%", () => {
    render(
      <StudioCanvas
        runId="r1"
        progress={{ percent: 100, stage: "completed" }}
      />,
    );
    expect(screen.getByRole("status")).toHaveTextContent("Render complete");
  });
});

// ---------------------------------------------------------------------------
// Bottom-bar orphan stub removal (AES704)
// ---------------------------------------------------------------------------

describe("Bottom-bar orphan stub removal (AES704)", () => {
  it("surface_studio_bottom_bar_component.tsx is removed from src/", async () => {
    const { stat } = await import("node:fs/promises");
    const path = await import("node:path");
    const stubPath = path.resolve(__dirname, "../src/surface_studio_bottom_bar_component.tsx");
    await expect(stat(stubPath)).rejects.toThrow();
  });

  it("no source file imports surface_studio_bottom_bar_component", async () => {
    const { readFile, readdir } = await import("node:fs/promises");
    const path = await import("node:path");
    const srcDir = path.resolve(__dirname, "../src");
    // Recurse so subdirectories are also scanned for orphan references.
    const walk = async (dir: string): Promise<string[]> => {
      const entries = await readdir(dir, { withFileTypes: true });
      const files: string[] = [];
      for (const entry of entries) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) {
          files.push(...(await walk(full)));
        } else if (
          entry.isFile() &&
          (entry.name.endsWith(".tsx") || entry.name.endsWith(".ts"))
        ) {
          files.push(full);
        }
      }
      return files;
    };
    const files = await walk(srcDir);
    expect(files.length).toBeGreaterThan(0);
    for (const file of files) {
      const content = await readFile(file, "utf-8");
      expect(content).not.toContain("bottom_bar");
      expect(content).not.toContain("StudioBottomBar");
    }
  });
});

// ---------------------------------------------------------------------------
// persistActiveRun / loadActiveRun — real helpers round-trip
// ---------------------------------------------------------------------------

describe("persistActiveRun / loadActiveRun — localStorage round-trip", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("persists runId and inputPath, loads back the runId", () => {
    persistActiveRun("r42", "/data/input/art.psd");
    expect(loadActiveRun()?.runId).toBe("r42");
    const raw = window.localStorage.getItem(RUN_KEY);
    expect(raw).not.toBeNull();
    const parsed = JSON.parse(raw!);
    expect(parsed.runId).toBe("r42");
    expect(parsed.inputPath).toBe("/data/input/art.psd");
  });

  it("returns null when no active run is stored", () => {
    expect(loadActiveRun()).toBeNull();
  });

  it("handles legacy plain-string values (backward compat)", () => {
    window.localStorage.setItem(RUN_KEY, "r1");
    expect(loadActiveRun()).toEqual({ runId: "r1", inputPath: "" });
  });
});

// ---------------------------------------------------------------------------
// StudioContainer — handleRender wiring, error paths, navigation side effect
// ---------------------------------------------------------------------------

describe("StudioContainer — handleRender wiring (PR-4)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("reports an error and does not render when no client is provided", () => {
    renderWithClient(<StudioContainer />, null);
    fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));
    expect(screen.getByTestId("studio-server-path-error")).toHaveTextContent(
      "Could not connect to the render server. The preview will retry when you reload.",
    );
  });

  it("reports an error and does not start a render when no file or server path is set", () => {
    const client = createMockClient();
    renderWithClient(<StudioContainer />, client);
    fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));
    expect(screen.getByTestId("studio-server-path-error")).toHaveTextContent(
      "Pick a PSD file or enter a server path before rendering",
    );
    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "start_render" }),
    );
  });

  it("surfaces a safe message (not the raw backend error) when startRender rejects", async () => {
    const client = createMockClient();
    vi.mocked(client.execute).mockRejectedValueOnce(new Error("render failed"));
    renderWithClient(<StudioContainer />, client);
    fireEvent.change(screen.getByTestId("studio-server-path-input"), {
      target: { value: "/psd/hoodie.psd" },
    });
    fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));
    const errorNode = await screen.findByTestId("studio-server-path-error");
    // Item 11: the raw backend message must not leak into the UI.
    expect(errorNode).toHaveTextContent("Could not start the render");
    expect(errorNode).not.toHaveTextContent("render failed");
  });

  it("persists the run and navigates to #queue on successful startRender", async () => {
    const client = createMockClient();
    vi.mocked(client.execute).mockResolvedValueOnce({
      operation: "start_render",
      handle: {
        runId: { value: "r42" },
        state: "validating",
        inputPath: { value: "/psd/hoodie.psd" },
      },
    });
    renderWithClient(<StudioContainer />, client);
    fireEvent.change(screen.getByTestId("studio-server-path-input"), {
      target: { value: "/psd/hoodie.psd" },
    });
    fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));
    await waitFor(() => expect(window.location.hash).toBe("#queue"));
    expect(client.execute).toHaveBeenCalledWith(
      expect.objectContaining({
        operation: "start_render",
        inputPath: { value: "/psd/hoodie.psd" },
      }),
    );
    expect(loadActiveRun()).toEqual({
      runId: "r42",
      inputPath: "/psd/hoodie.psd",
    });
  });

  it("prefills the server path field from the persisted inputPath on mount", () => {
    persistActiveRun("r42", "/psd/art.psd");
    renderWithClient(<StudioContainer />, createMockClient());
    const input = screen.getByTestId("studio-server-path-input") as HTMLInputElement;
    expect(input.value).toBe("/psd/art.psd");
  });

  it("revokes stale renderPreviewUrl and resets output state before a new render", async () => {
    const createObjectURL = vi.fn(() => "blob:stale-preview");
    const revokeObjectURL = vi.fn();
    URL.createObjectURL = createObjectURL as unknown as typeof URL.createObjectURL;
    URL.revokeObjectURL = revokeObjectURL as unknown as typeof URL.revokeObjectURL;

    const watchCallbacks: WatchInput[] = [];
    const client = createPreviewMockClient({ watchCallbacks });
    window.location.hash = "#studio";
    persistActiveRun("r7", "/psd/hoodie.psd");
    renderWithClient(<StudioContainer />, client);

    // Mount subscribes to watchProgress (possibly twice due to setActiveRunId re-render).
    await waitFor(() => expect(watchCallbacks.length).toBeGreaterThanOrEqual(1));
    // Use the last subscription, which captures the resolved activeRunId.
    watchCallbacks[watchCallbacks.length - 1]?.onComplete?.({
      available: true,
      video_path: "/out/hoodie.mp4",
      size_bytes: 9,
      state: "completed",
    });
    await waitFor(() => expect(createObjectURL).toHaveBeenCalled());
    // Flush React state updates from setRenderPreviewUrl before clicking RENDER.
    await act(async () => {});

    fireEvent.change(screen.getByTestId("studio-server-path-input"), {
      target: { value: "/psd/new.psd" },
    });
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: /play_arrow RENDER/i }));
    });

    expect(revokeObjectURL).toHaveBeenCalledWith("blob:stale-preview");
  });
});

// ---------------------------------------------------------------------------
// QueueContainer — persistence integration (seed via real persistActiveRun)
// ---------------------------------------------------------------------------

describe("QueueContainer — persistence integration (PR-4)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("picks up a run persisted via persistActiveRun on mount", () => {
    persistActiveRun("r42", "/psd/hoodie.psd");
    const client = createMockClient();
    renderWithClient(<QueueContainer />, client);
    // ActiveProcessing renders the basename of input_path as the filename.
    expect(screen.getByRole("heading", { name: "hoodie.psd" })).toBeInTheDocument();
  });

  it("shows the idle state when no active run is stored", () => {
    renderWithClient(<QueueContainer />, createMockClient());
    expect(screen.getByText("No active render.")).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Completed-run preview path (merged plan Item 1, PR 3)
// onComplete → downloadOutputAggregate → object URL → renderPreviewUrl,
// sanitize guard, real caption, real download, revoke lifecycle.
// ---------------------------------------------------------------------------

type WatchInput = {
  operation: string;
  onComplete?: (meta: {
    available: boolean;
    video_path: string | null;
    size_bytes: number | null;
    state: string;
  }) => void;
};

function createPreviewMockClient(options: {
  watchCallbacks: WatchInput[];
  downloadBlob?: Blob;
  downloadFilename?: string;
  downloadRejects?: boolean;
}): IClientAggregate {
  return {
    execute: vi.fn(async (input: { operation: string }) => {
      switch (input.operation) {
        case "start_render":
          return { handle: { runId: { value: "mock-run-id" } } };
        case "watch_progress":
          options.watchCallbacks.push(input as WatchInput);
          return { unsubscribe: () => undefined };
        case "list_completed_runs":
          return { completedRuns: [] };
        case "download_output":
          if (options.downloadRejects) {
            throw new Error("download failed");
          }
          return {
            download: {
              blob: options.downloadBlob ?? new Blob(["mp4-bytes"], { type: "video/mp4" }),
              filename: options.downloadFilename ?? "hoodie.mp4",
              sizeBytes: 9,
            },
          };
        default:
          return {};
      }
    }),
  } as unknown as IClientAggregate;
}

describe("StudioContainer — completed-run preview path (Item 1 PR 3)", () => {
  let createObjectURL: ReturnType<typeof vi.fn>;
  let revokeObjectURL: ReturnType<typeof vi.fn>;
  let clickSpy: ReturnType<typeof vi.spyOn>;
  let originalCreateObjectURL: typeof URL.createObjectURL;
  let originalRevokeObjectURL: typeof URL.revokeObjectURL;

  beforeEach(() => {
    window.localStorage.clear();
    window.sessionStorage.clear();
    window.location.hash = "#studio";
    originalCreateObjectURL = URL.createObjectURL;
    originalRevokeObjectURL = URL.revokeObjectURL;
    createObjectURL = vi.fn(() => "blob:render-preview");
    revokeObjectURL = vi.fn();
    URL.createObjectURL = createObjectURL as unknown as typeof URL.createObjectURL;
    URL.revokeObjectURL = revokeObjectURL as unknown as typeof URL.revokeObjectURL;
    clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  });

  afterEach(() => {
    window.localStorage.clear();
    window.location.hash = "";
    clickSpy.mockRestore();
    URL.createObjectURL = originalCreateObjectURL;
    URL.revokeObjectURL = originalRevokeObjectURL;
    vi.restoreAllMocks();
  });

  it("wires onComplete → downloadOutputAggregate → blob: preview URL and keeps pt-active-run", async () => {
    const watchCallbacks: WatchInput[] = [];
    const client = createPreviewMockClient({ watchCallbacks });
    persistActiveRun("r9", "/psd/hoodie.psd");
    renderWithClient(<StudioContainer />, client);

    // Mount-time reconciliation: non-terminal run → watchProgress re-subscribed.
    await waitFor(() => expect(watchCallbacks.length).toBe(1));

    watchCallbacks[0]!.onComplete?.({
      available: true,
      video_path: "/out/hoodie.mp4",
      size_bytes: 9,
      state: "completed",
    });

    await waitFor(() =>
      expect(createObjectURL).toHaveBeenCalledTimes(1),
    );
    // pt-active-run survives completion so Studio can consume it on mount.
    expect(loadActiveRun()?.runId).toBe("r9");
  });

  it("shows the real video, caption, and triggers a real download in the preview modal", async () => {
    const watchCallbacks: WatchInput[] = [];
    const client = createPreviewMockClient({
      watchCallbacks,
      downloadFilename: "hoodie.mp4",
    });
    persistActiveRun("r9", "/psd/hoodie.psd");
    renderWithClient(<StudioContainer />, client);
    await waitFor(() => expect(watchCallbacks.length).toBe(1));
    watchCallbacks[0]!.onComplete?.({
      available: true,
      video_path: "/out/hoodie.mp4",
      size_bytes: 9,
      state: "completed",
    });
    await waitFor(() => expect(createObjectURL).toHaveBeenCalled());

    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    const video = await screen.findByTestId("studio-render-video");
    expect(video).toHaveAttribute("src", "blob:render-preview");
    expect(screen.getByTestId("studio-render-caption")).toHaveTextContent("hoodie.mp4");
    expect(screen.getByTestId("studio-render-caption")).toHaveTextContent("H.264");

    const downloadBtn = screen.getByTestId("studio-render-download");
    expect(downloadBtn).toBeEnabled();
    fireEvent.click(downloadBtn);
    await waitFor(() => expect(clickSpy).toHaveBeenCalled());
    expect(revokeObjectURL).not.toHaveBeenCalled();
  });

  it("clears pt-active-run after consuming a terminal run on mount and still shows the preview", async () => {
    const client = createPreviewMockClient({ watchCallbacks: [] });
    persistActiveRun("r8", "/psd/hoodie.psd");
    window.localStorage.setItem(
      "pt-completed-runs",
      JSON.stringify([{ id: "r8", outputPath: "/out/hoodie.mp4", sizeBytes: 9, durationSeconds: 5 }]),
    );
    renderWithClient(<StudioContainer />, client);

    await waitFor(() => expect(createObjectURL).toHaveBeenCalledTimes(1));
    expect(client.execute).toHaveBeenCalledWith(
      expect.objectContaining({ operation: "download_output" }),
    );
    await waitFor(() => expect(loadActiveRun()).toBeNull());

    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(await screen.findByTestId("studio-render-video")).toHaveAttribute(
      "src",
      "blob:render-preview",
    );
  });

  it("retains pt-active-run when terminal-run fetch fails on mount (reload can retry)", async () => {
    const client = createPreviewMockClient({ watchCallbacks: [], downloadRejects: true });
    persistActiveRun("r8", "/psd/hoodie.psd");
    window.localStorage.setItem(
      "pt-completed-runs",
      JSON.stringify([{ id: "r8", outputPath: "/out/hoodie.mp4", sizeBytes: 9, durationSeconds: 5 }]),
    );
    const removeItemSpy = vi.spyOn(window.localStorage, "removeItem");
    renderWithClient(<StudioContainer />, client);

    // download_output rejects → fetchRenderOutput returns false → clearActiveRun NOT called.
    await waitFor(() =>
      expect(client.execute).toHaveBeenCalledWith(
        expect.objectContaining({ operation: "download_output" }),
      ),
    );
    await act(async () => {});
    // pt-active-run must still be present so a reload can retry the fetch.
    expect(loadActiveRun()?.runId).toBe("r8");
    expect(removeItemSpy).not.toHaveBeenCalled();
    // renderError is set from the catch branch — open the preview modal to see it.
    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(await screen.findByTestId("studio-render-error")).toHaveTextContent(
      "Could not load the rendered preview.",
    );
    // No video element (URL was never created).
    expect(screen.queryByTestId("studio-render-video")).not.toBeInTheDocument();
  });

  it("sets renderError and keeps download disabled when downloadOutputAggregate fails", async () => {
    const watchCallbacks: WatchInput[] = [];
    const client = createPreviewMockClient({ watchCallbacks, downloadRejects: true });
    persistActiveRun("r9", "/psd/hoodie.psd");
    renderWithClient(<StudioContainer />, client);
    await waitFor(() => expect(watchCallbacks.length).toBe(1));
    watchCallbacks[0]!.onComplete?.({
      available: true,
      video_path: "/out/hoodie.mp4",
      size_bytes: 9,
      state: "completed",
    });

    await waitFor(() =>
      expect(client.execute).toHaveBeenCalledWith(
        expect.objectContaining({ operation: "download_output" }),
      ),
    );
    await act(async () => {});
    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(await screen.findByTestId("studio-render-error")).toHaveTextContent(
      "Could not load the rendered preview.",
    );
    expect(screen.getByTestId("studio-render-download")).toBeDisabled();
    expect(screen.queryByTestId("studio-render-video")).not.toBeInTheDocument();
    // createObjectURL was never called → renderPreviewUrl stayed undefined.
    expect(createObjectURL).not.toHaveBeenCalled();
  });

  it("reopens the preview modal and recreates a fresh object URL from the retained blob", async () => {
    const watchCallbacks: WatchInput[] = [];
    const client = createPreviewMockClient({ watchCallbacks });
    persistActiveRun("r9", "/psd/hoodie.psd");
    renderWithClient(<StudioContainer />, client);
    await waitFor(() => expect(watchCallbacks.length).toBe(1));
    watchCallbacks[0]!.onComplete?.({
      available: true,
      video_path: "/out/hoodie.mp4",
      size_bytes: 9,
      state: "completed",
    });
    await waitFor(() => expect(createObjectURL).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(screen.getByTestId("studio-render-video")).toHaveAttribute("src", "blob:render-preview");

    fireEvent.click(screen.getByRole("button", { name: "Close preview modal" }));
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:render-preview");

    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:render-preview");
    // A fresh object URL was created on reopen (call 3: mount-fetch + first open + reopen).
    expect(createObjectURL).toHaveBeenCalledTimes(3);
    expect(screen.getByTestId("studio-render-video")).toHaveAttribute("src", "blob:render-preview");
  });

  it("no client: no download_output call and no state mutation on mount", () => {
    // Pass null explicitly — the container must bail before any fetch.
    const client: IClientAggregate | null = null;
    renderWithClient(<StudioContainer />, client);
    expect(client).toBeNull();
    expect(screen.queryByTestId("studio-render-error")).not.toBeInTheDocument();
    expect(screen.queryByTestId("studio-render-video")).not.toBeInTheDocument();
  });

  it("mount-time reconciliation with no stored run: no download_output call and no watch subscription", async () => {
    const watchCallbacks: WatchInput[] = [];
    const client = createPreviewMockClient({ watchCallbacks });
    window.localStorage.clear();
    renderWithClient(<StudioContainer />, client);

    await act(async () => {});
    expect(watchCallbacks.length).toBe(0);
    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "download_output" }),
    );
    expect(loadActiveRun()).toBeNull();
  });
});

describe("StudioCanvas — preview modal guard and revoke lifecycle (Item 1 PR 3)", () => {
  let revokeObjectURL: ReturnType<typeof vi.fn>;
  let originalCreateObjectURL: typeof URL.createObjectURL;
  let originalRevokeObjectURL: typeof URL.revokeObjectURL;

  beforeEach(() => {
    originalCreateObjectURL = URL.createObjectURL;
    originalRevokeObjectURL = URL.revokeObjectURL;
    revokeObjectURL = vi.fn();
    URL.createObjectURL = vi.fn(() => "blob:x") as unknown as typeof URL.createObjectURL;
    URL.revokeObjectURL = revokeObjectURL as unknown as typeof URL.revokeObjectURL;
  });

  afterEach(() => {
    URL.createObjectURL = originalCreateObjectURL;
    URL.revokeObjectURL = originalRevokeObjectURL;
  });

  it("renders the real MP4 through the sanitize guard and revokes on modal close", () => {
    render(
      <StudioCanvas
        renderPreviewUrl="blob:render-1"
        renderInfo={{ runId: "r1", filename: "hoodie.mp4", sizeBytes: 9, codec: "H.264" }}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(screen.getByTestId("studio-render-video")).toHaveAttribute("src", "blob:render-1");

    fireEvent.click(screen.getByRole("button", { name: "Close preview modal" }));
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:render-1");
  });

  it("blocks a hostile renderPreviewUrl scheme (no video, no modal)", () => {
    render(<StudioCanvas renderPreviewUrl="javascript:alert(1)" />);
    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    expect(screen.queryByTestId("studio-render-video")).not.toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("No render output yet");
  });

  it("delegates the modal download to onDownloadRender", () => {
    const onDownloadRender = vi.fn();
    render(
      <StudioCanvas
        renderPreviewUrl="blob:render-1"
        renderInfo={{ runId: "r1", codec: "H.264" }}
        onDownloadRender={onDownloadRender}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /Preview rendered result/i }));
    fireEvent.click(screen.getByTestId("studio-render-download"));
    expect(onDownloadRender).toHaveBeenCalledTimes(1);
  });

  it("revokes the object URL on unmount", () => {
    const { unmount } = render(
      <StudioCanvas renderPreviewUrl="blob:render-2" />,
    );
    unmount();
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:render-2");
  });
});
