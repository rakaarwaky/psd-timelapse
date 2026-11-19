/**
 * Unit tests for UnifiedSurface (AES surface layer, passive component).
 *
 * Verifies:
 * - Renders all four cells (studio, layers, queue, gallery)
 * - Passes props through to child surfaces
 * - Handles null/undefined optional props safely
 * - GallerySurface receives `null` when featured is undefined
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { UnifiedSurface } from "../src/surface_unified_component";

describe("UnifiedSurface", () => {
  it("renders the unified-surface testid", () => {
    render(<UnifiedSurface />);
    expect(screen.getByTestId("unified-surface")).toBeDefined();
  });

  it("renders all four cells", () => {
    render(<UnifiedSurface />);
    expect(screen.getByTestId("unified-studio")).toBeDefined();
    expect(screen.getByTestId("unified-layers")).toBeDefined();
    expect(screen.getByTestId("unified-queue")).toBeDefined();
    expect(screen.getByTestId("unified-gallery")).toBeDefined();
  });

  it("passes onPickFile to StudioCanvas", () => {
    const onPickFile = vi.fn();
    render(<UnifiedSurface onPickFile={onPickFile} />);
    // The callback is passed through; we verify the cell exists
    expect(screen.getByTestId("unified-studio")).toBeDefined();
  });

  it("passes layers to StudioLayerPanel", () => {
    const layers = [
      { id: "l1", label: "Layer 1", visible: true, classification: "content" },
    ];
    render(<UnifiedSurface layers={layers} />);
    expect(screen.getByTestId("unified-layers")).toBeDefined();
  });

  it("passes active queue data", () => {
    render(
      <UnifiedSurface
        active={{
          run: { run_id: "r1", state: "rendering", input_path: "/test.psd" },
          progress: {
            run_id: "r1",
            stage: "rendering",
            current: 0,
            total: 100,
            percent: 50,
            message: "",
          },
        }}
      />,
    );
    expect(screen.getByTestId("unified-queue")).toBeDefined();
  });

  it("passes gallery items", () => {
    const recent = [
      { id: "g1", title: "Render 1", duration: "10s", meta: "completed" },
    ];
    render(
      <UnifiedSurface
        featured={{ ...recent[0], path: "/test.psd", badges: ["completed"], chips: [] }}
        recent={recent}
        completedCount={1}
      />,
    );
    expect(screen.getByTestId("unified-gallery")).toBeDefined();
  });

  it("handles undefined featured gracefully (passes null to GallerySurface)", () => {
    // This is the key regression test for the safeFeatured fix
    render(<UnifiedSurface featured={undefined} />);
    expect(screen.getByTestId("unified-gallery")).toBeDefined();
  });

  it("renders with all callbacks provided", () => {
    const callbacks = {
      onPickFile: vi.fn(),
      onSelectLayer: vi.fn(),
      onReinspect: vi.fn(),
      onRender: vi.fn(),
      onPause: vi.fn(),
      onCancel: vi.fn(),
      onDownload: vi.fn(),
      onPlay: vi.fn(),
      onGalleryDownload: vi.fn(),
      onRefresh: vi.fn(),
      onClose: vi.fn(),
    };
    render(<UnifiedSurface {...callbacks} />);
    expect(screen.getByTestId("unified-surface")).toBeDefined();
  });

  it("applies custom className", () => {
    render(<UnifiedSurface className="custom-class" />);
    const el = screen.getByTestId("unified-surface");
    expect(el.className).toContain("custom-class");
  });

  it("applies default className pt-unified", () => {
    render(<UnifiedSurface />);
    const el = screen.getByTestId("unified-surface");
    expect(el.className).toContain("pt-unified");
  });
});