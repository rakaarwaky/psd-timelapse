/**
 * Unit category (AES704): StudioLayerPanel renders real layer rows and
 * file metadata from props, falls back to DEFAULT_LAYERS/caption when
 * props are absent, and delegates file pick + re-inspect to callbacks.
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  StudioLayerPanel,
  type StudioLayerRow,
  type StudioFileMeta,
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

const REAL_FILE_META: StudioFileMeta = {
  name: "sycan-front-shirt.psd",
  sizeLabel: "184.2 MB · RGB 16-bit",
  dimensions: "3000 × 3000",
  layerCount: 2,
};

function renderPanel(props: Partial<Parameters<typeof StudioLayerPanel>[0]> = {}) {
  const base = {
    layers: REAL_LAYERS,
    fileMeta: REAL_FILE_META,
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

  it("renders real file metadata name, size, dimensions, layer count", () => {
    renderPanel();
    expect(screen.getByText("sycan-front-shirt.psd")).toBeInTheDocument();
    expect(
      screen.getByText("184.2 MB · RGB 16-bit · 3000 × 3000 · 2 layers"),
    ).toBeInTheDocument();
  });
});

describe("StudioLayerPanel — fallback when props absent", () => {
  it("falls back to DEFAULT_LAYERS caption when no layers/fileMeta provided", () => {
    const utils = renderPanel({ layers: undefined, fileMeta: undefined });
    // Hard-coded fallback caption (title attribute carries the full name)
    expect(
      screen.getByTitle("hoodie_oversize_apparel_design.psd"),
    ).toBeInTheDocument();
    expect(screen.getByText("184.2 MB · RGB 16-bit")).toBeInTheDocument();
    // Fallback layer labels (10 DEFAULT_LAYERS)
    expect(screen.getByText("Base Fabric Body Silhouette")).toBeInTheDocument();
    expect(screen.getByText("10")).toBeInTheDocument();
    utils.unmount();
  });
});

describe("StudioLayerPanel — file pick delegation", () => {
  it("invokes onPickFile with the selected File on drop", () => {
    const onPickFile = vi.fn();
    renderPanel({ onPickFile });

    const dropzone = screen.getByRole("button", {
      name: "Drop PSD file or click to browse",
    });
    const fakeFile = new File(["psd"], "my_design.psd", {
      type: "application/octet-stream",
    });

    fireEvent.drop(dropzone, {
      dataTransfer: {
        files: [fakeFile],
      },
    });

    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
  });

  it("invokes onPickFile when the file input changes", () => {
    const onPickFile = vi.fn();
    renderPanel({ onPickFile });

    const input = screen.getByTestId("studio-file-input");
    const fakeFile = new File(["psd"], "another.psd", {
      type: "application/octet-stream",
    });

    fireEvent.change(input, { target: { files: [fakeFile] } });

    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
  });
});

describe("StudioLayerPanel — re-inspect + select callbacks", () => {
  it("invokes onReinspect when the refresh button is clicked", () => {
    const onReinspect = vi.fn();
    renderPanel({ onReinspect });

    const refreshBtn = screen.getByRole("button", {
      name: "Refresh PSD document",
    });
    fireEvent.click(refreshBtn);
    expect(onReinspect).toHaveBeenCalledTimes(1);
  });

  it("invokes onSelectLayer when a layer row is clicked", () => {
    const onSelectLayer = vi.fn();
    renderPanel({ onSelectLayer });

    const row = screen.getByText("layer-0");
    fireEvent.click(row);
    expect(onSelectLayer).toHaveBeenCalledTimes(1);
    expect(onSelectLayer).toHaveBeenCalledWith("layer-0");
  });
});
