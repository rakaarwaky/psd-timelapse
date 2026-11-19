/**
 * Unit category (AES704): StudioLayerPanel renders real layer rows
 * from props and falls back to DEFAULT_LAYERS when props are absent.
 * Upload, drag-drop, and re-inspection are tested in
 * unit_studio_canvas_upload.test.tsx (moved to StudioCanvas in PR 1).
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  StudioLayerPanel,
  type StudioLayerRow,
} from "../src/surface_studio_layer_panel_component";

const REAL_LAYERS: readonly StudioLayerRow[] = [
  {
    id: "layer-0",
    label: "Collar & Neck Ribbing",
    visible: true,
    classification: "seam",
  },
  {
    id: "layer-1",
    label: "Chest Graphic",
    visible: false,
    classification: "graphic",
  },
];

function renderPanel(props: Partial<Parameters<typeof StudioLayerPanel>[0]> = {}) {
  const base = {
    layers: REAL_LAYERS,
    ...props,
  };
  return render(<StudioLayerPanel {...base} />);
}

describe("StudioLayerPanel — real layer rows", () => {
  it("renders real layer labels with synthetic ids and classification chips", () => {
    renderPanel();
    expect(screen.getByText("layer-0")).toBeInTheDocument();
    expect(screen.getByText("Collar & Neck Ribbing")).toBeInTheDocument();
    expect(screen.getByText("seam")).toBeInTheDocument();

    expect(screen.getByText("layer-1")).toBeInTheDocument();
    expect(screen.getByText("Chest Graphic")).toBeInTheDocument();
    expect(screen.getByText("graphic")).toBeInTheDocument();

    // Layer count badge reflects real layers
    expect(screen.getByText("2")).toBeInTheDocument();
  });
});

describe("StudioLayerPanel — fallback when props absent", () => {
  it("falls back to DEFAULT_LAYERS when no layers provided", () => {
    const utils = renderPanel({ layers: undefined });
    // Fallback layer labels (10 DEFAULT_LAYERS)
    expect(screen.getByText("Base Fabric Body Silhouette")).toBeInTheDocument();
    expect(screen.getByText("10")).toBeInTheDocument();
    utils.unmount();
  });
});

describe("StudioLayerPanel — select + visibility callbacks", () => {
  it("invokes onSelectLayer when a layer row is clicked", () => {
    const onSelectLayer = vi.fn();
    renderPanel({ onSelectLayer });

    const row = screen.getByText("layer-0");
    fireEvent.click(row);
    expect(onSelectLayer).toHaveBeenCalledTimes(1);
    expect(onSelectLayer).toHaveBeenCalledWith("layer-0");
  });

  it("toggles layer visibility when the visibility button is clicked", () => {
    renderPanel();
    const visibilityBtn = screen.getByRole("button", {
      name: "Toggle visibility for layer Collar & Neck Ribbing",
    });

    fireEvent.click(visibilityBtn);
    // The layer should now be hidden (opacity 0.4)
    const layerRow = screen.getByText("layer-0").closest("li");
    expect(layerRow).toHaveStyle({ opacity: "0.4" });
  });

  it("filters layers by search query", () => {
    renderPanel();
    const searchInput = screen.getByRole("textbox", { name: "Search layers" });

    fireEvent.change(searchInput, { target: { value: "Collar" } });
    expect(screen.getByText("Collar & Neck Ribbing")).toBeInTheDocument();
    expect(screen.queryByText("Chest Graphic")).not.toBeInTheDocument();
  });

  it("shows empty state message when search matches nothing", () => {
    renderPanel();
    const searchInput = screen.getByRole("textbox", { name: "Search layers" });

    fireEvent.change(searchInput, { target: { value: "nonexistent" } });
    expect(screen.getByText(/No layers matching/)).toBeInTheDocument();
  });
});