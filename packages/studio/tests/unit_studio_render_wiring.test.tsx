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

import { render, screen, fireEvent, waitFor } from "@testing-library/react";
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
      "Server client not available",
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
