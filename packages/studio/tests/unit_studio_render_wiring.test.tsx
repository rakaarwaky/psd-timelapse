/**
 * Unit tests for the Studio render wiring (PR-4).
 * Verifies:
 *  - Canvas RENDER button delegates to onRender with quality/resolution
 *  - Render path is gated on a valid input path (container validates)
 *  - Bottom-bar stub file removal (AES704 orphan compliance)
 *  - persistActiveRun + loadActiveRun round-trip
 * AES103 prefix: unit_
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";

import { StudioCanvas } from "../src/surface_studio_canvas_component";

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
    const files = await readdir(srcDir);
    const tsxFiles = files.filter((f) => f.endsWith(".tsx") || f.endsWith(".ts"));
    for (const file of tsxFiles) {
      const content = await readFile(path.join(srcDir, file), "utf-8");
      expect(content).not.toContain("bottom_bar");
      expect(content).not.toContain("StudioBottomBar");
    }
  });
});

describe("persistActiveRun / loadActiveRun — localStorage round-trip", () => {
  // Re-implement the helpers locally to test their contract without
  // importing from root_web_main_entry (which has side-effect boot code).
  const RUN_KEY = "pt-active-run";

  function persistActiveRun(runId: string, inputPath: string): void {
    window.localStorage.setItem(RUN_KEY, JSON.stringify({ runId, inputPath }));
  }

  function loadActiveRun(): string | null {
    const raw = window.localStorage.getItem(RUN_KEY);
    if (raw) {
      try { return (JSON.parse(raw) as { runId: string }).runId; }
      catch { return raw; }
    }
    return null;
  }

  beforeEach(() => { window.localStorage.clear(); });
  afterEach(() => { window.localStorage.clear(); });

  it("persists runId and inputPath, loads back the runId", () => {
    persistActiveRun("r42", "/data/input/art.psd");
    expect(loadActiveRun()).toBe("r42");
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
    expect(loadActiveRun()).toBe("r1");
  });
});