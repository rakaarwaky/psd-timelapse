/**
 * Unit category (AES704): StudioLayerPanel renders real layer rows
 * from props and shows an empty state when no PSD is imported.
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

function renderPanel(
  props: Partial<Parameters<typeof StudioLayerPanel>[0]> = {},
) {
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

describe("StudioLayerPanel — empty state when no PSD imported", () => {
  it("shows the empty-state message and no fake layers when no layers provided", () => {
    renderPanel({ layers: undefined });
    expect(screen.getByText(/No PSD imported yet/)).toBeInTheDocument();
    // No placeholder layer rows are rendered without a live payload.
    expect(screen.queryByText("Collar & Neck Ribbing")).not.toBeInTheDocument();
    expect(
      screen.queryByText("Base Fabric Body Silhouette"),
    ).not.toBeInTheDocument();
    // Layer count badge reflects zero layers.
    expect(screen.getByText("0")).toBeInTheDocument();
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

describe("StudioLayerPanel — layer action menu and drag-and-drop (Issue #309)", () => {
  it("clicking the ⋮ menu button opens the action menu with Remove", () => {
    renderPanel();
    const menuBtn = screen.getByRole("button", {
      name: "Layer options Collar & Neck Ribbing",
    });

    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    fireEvent.click(menuBtn);

    const menu = screen.getByRole("menu");
    expect(menu).toBeInTheDocument();
    expect(screen.getByTestId("studio-layer-remove-layer-0")).toHaveTextContent(
      "Remove",
    );
  });

  it("clicking Remove invokes onRemoveLayer with layer ID, stops propagation, and closes menu", () => {
    const onRemoveLayer = vi.fn();
    const onSelectLayer = vi.fn();
    renderPanel({ onRemoveLayer, onSelectLayer });

    const menuBtn = screen.getByRole("button", {
      name: "Layer options Collar & Neck Ribbing",
    });
    fireEvent.click(menuBtn);

    const removeBtn = screen.getByTestId("studio-layer-remove-layer-0");
    fireEvent.click(removeBtn);

    expect(onRemoveLayer).toHaveBeenCalledTimes(1);
    expect(onRemoveLayer).toHaveBeenCalledWith("layer-0");
    // Click propagation stopped: does not select the row
    expect(onSelectLayer).not.toHaveBeenCalled();
    // Menu is closed after removal
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("dismisses open menu on outside click or Escape key", () => {
    renderPanel();
    const menuBtn = screen.getByRole("button", {
      name: "Layer options Collar & Neck Ribbing",
    });
    fireEvent.click(menuBtn);
    expect(screen.getByRole("menu")).toBeInTheDocument();

    // Escape closes the menu
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    // Reopen and test outside click
    fireEvent.click(menuBtn);
    expect(screen.getByRole("menu")).toBeInTheDocument();

    fireEvent.mouseDown(document.body);
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("drag-and-drop reordering between two rows invokes onRearrangeLayers with correct indices", () => {
    const onRearrangeLayers = vi.fn();
    renderPanel({ onRearrangeLayers });

    const row0 = screen.getByTestId("studio-layer-row-layer-0");
    const row1 = screen.getByTestId("studio-layer-row-layer-1");

    const dataTransfer = {
      data: {} as Record<string, string>,
      effectAllowed: "",
      dropEffect: "",
      setData(format: string, data: string) {
        this.data[format] = data;
      },
      getData(format: string) {
        return this.data[format] || "";
      },
    };

    // Drag row0 over row1 and drop
    fireEvent.dragStart(row0, { dataTransfer });
    expect(row0).toHaveClass("pt-studio-sidebar-layer-dragging");

    fireEvent.dragEnter(row1, { dataTransfer });
    fireEvent.dragOver(row1, { dataTransfer });
    expect(row1).toHaveClass("pt-studio-sidebar-layer-drag-over");

    fireEvent.drop(row1, { dataTransfer });

    expect(onRearrangeLayers).toHaveBeenCalledTimes(1);
    expect(onRearrangeLayers).toHaveBeenCalledWith(0, 1);
  });
});
