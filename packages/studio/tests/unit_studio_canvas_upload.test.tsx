/**
 * Unit category (AES704): StudioCanvas renders upload button, empty-state
 * dropzone, drag-and-drop, re-inspect button, file input reset, and
 * dynamic canvas chip with fileMeta.
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StudioCanvas } from "../src/surface_studio_canvas_component";
import type { StudioFileMeta } from "../src/surface_studio_layer_panel_component";

function renderCanvas(props: Partial<Parameters<typeof StudioCanvas>[0]> = {}) {
  return render(<StudioCanvas {...props} />);
}

describe("StudioCanvas — upload button", () => {
  it("does not render Upload button when hasDocument is false", () => {
    renderCanvas({ hasDocument: false });
    expect(screen.queryByTestId("studio-upload-btn")).not.toBeInTheDocument();
  });

  it("renders Replace button when hasDocument is true", () => {
    renderCanvas({ hasDocument: true });
    const uploadBtn = screen.getByTestId("studio-upload-btn");
    expect(uploadBtn).toBeInTheDocument();
    expect(uploadBtn).toHaveAttribute("aria-label", "Replace PSD document");
    expect(uploadBtn).toHaveTextContent("Replace");
  });

  it("upload button triggers file input click", () => {
    renderCanvas({ hasDocument: true });
    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    const clickSpy = vi.spyOn(fileInput, "click");

    fireEvent.click(screen.getByTestId("studio-upload-btn"));
    expect(clickSpy).toHaveBeenCalledTimes(1);
  });
});

describe("StudioCanvas — render button empty state", () => {
  it("applies pt-studio-bottom-render--empty class when hasDocument is false", () => {
    renderCanvas({ hasDocument: false });
    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    expect(renderBtn).toHaveClass("pt-studio-bottom-render--empty");
    expect(renderBtn).not.toBeDisabled();
  });

  it("does not apply --empty class when hasDocument is true", () => {
    renderCanvas({ hasDocument: true });
    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    expect(renderBtn).not.toHaveClass("pt-studio-bottom-render--empty");
  });

  it("is clickable but not disabled when hasDocument is false", () => {
    renderCanvas({ hasDocument: false });
    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    expect(renderBtn).not.toBeDisabled();
    expect(renderBtn).toBeInTheDocument();
  });

  it("renders RENDER normally when hasDocument is true", () => {
    renderCanvas({ hasDocument: true });
    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    expect(renderBtn).not.toBeDisabled();
  });
});

describe("StudioCanvas — empty state dropzone", () => {
  it("renders centered dropzone when hasDocument is false", () => {
    renderCanvas({ hasDocument: false });
    const dropzone = screen.getByTestId("studio-canvas-empty-dropzone");
    expect(dropzone).toBeInTheDocument();
    expect(dropzone).toHaveTextContent("Click or drag new .PSD to replace");
    expect(dropzone).toHaveTextContent("Photoshop CC 2024+ · Max 500 MB");
  });

  it("does not render dropzone when hasDocument is true", () => {
    renderCanvas({ hasDocument: true });
    expect(
      screen.queryByTestId("studio-canvas-empty-dropzone"),
    ).not.toBeInTheDocument();
  });

  it("clicking dropzone triggers file input click", () => {
    renderCanvas({ hasDocument: false });
    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    const clickSpy = vi.spyOn(fileInput, "click");

    fireEvent.click(screen.getByTestId("studio-canvas-empty-dropzone"));
    expect(clickSpy).toHaveBeenCalledTimes(1);
  });

  it("pressing Enter on dropzone triggers file input click and preventDefault", () => {
    renderCanvas({ hasDocument: false });
    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    const clickSpy = vi.spyOn(fileInput, "click");

    const dropzone = screen.getByTestId("studio-canvas-empty-dropzone");
    const event = new KeyboardEvent("keydown", {
      key: "Enter",
      bubbles: true,
      cancelable: true,
    });
    dropzone.dispatchEvent(event);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(event.defaultPrevented).toBe(true);
  });

  it("pressing Space on dropzone triggers file input click and preventDefault", () => {
    renderCanvas({ hasDocument: false });
    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    const clickSpy = vi.spyOn(fileInput, "click");

    const dropzone = screen.getByTestId("studio-canvas-empty-dropzone");
    const event = new KeyboardEvent("keydown", {
      key: " ",
      bubbles: true,
      cancelable: true,
    });
    dropzone.dispatchEvent(event);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(event.defaultPrevented).toBe(true);
  });
});

describe("StudioCanvas — drag-and-drop", () => {
  it("drop onto stage calls onPickFile with the dropped file", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: false });

    const stage = screen.getByTestId("studio-canvas-stage");
    const fakeFile = new File(["psd"], "test.psd", {
      type: "application/octet-stream",
    });

    fireEvent.drop(stage, {
      dataTransfer: { files: [fakeFile] },
    });

    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
  });

  it("drop works when hasDocument is true (replacement)", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: true });

    const stage = screen.getByTestId("studio-canvas-stage");
    const fakeFile = new File(["psd"], "replacement.psd", {
      type: "application/octet-stream",
    });

    fireEvent.drop(stage, {
      dataTransfer: { files: [fakeFile] },
    });

    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
  });

  it("drop with image file type calls onPickFile", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: false });

    const stage = screen.getByTestId("studio-canvas-stage");
    const fakeFile = new File(["img"], "photo.png", {
      type: "image/png",
    });

    fireEvent.drop(stage, {
      dataTransfer: { files: [fakeFile] },
    });

    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
  });

  it("drop with non-PSD/image file does not call onPickFile", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: false });

    const stage = screen.getByTestId("studio-canvas-stage");
    const fakeFile = new File(["txt"], "notes.txt", {
      type: "text/plain",
    });

    fireEvent.drop(stage, {
      dataTransfer: { files: [fakeFile] },
    });

    expect(onPickFile).not.toHaveBeenCalled();
  });

  it("drop with empty files does not call onPickFile", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: false });

    const stage = screen.getByTestId("studio-canvas-stage");

    expect(() => {
      fireEvent.drop(stage, { dataTransfer: { files: [] } });
    }).not.toThrow();
    expect(onPickFile).not.toHaveBeenCalled();
  });

  it("drop with missing dataTransfer.files does not call onPickFile", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: false });

    const stage = screen.getByTestId("studio-canvas-stage");

    expect(() => {
      fireEvent.drop(stage, { dataTransfer: {} });
    }).not.toThrow();
    expect(onPickFile).not.toHaveBeenCalled();
  });

  it("drop with uppercase .PSD calls onPickFile", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile, hasDocument: false });

    const stage = screen.getByTestId("studio-canvas-stage");
    const fakeFile = new File(["psd"], "TEST.PSD", {
      type: "application/octet-stream",
    });

    fireEvent.drop(stage, {
      dataTransfer: { files: [fakeFile] },
    });

    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
  });

  it("shows drag overlay on drag-over when hasDocument is true", () => {
    renderCanvas({ hasDocument: true });
    const stage = screen.getByTestId("studio-canvas-stage");

    fireEvent.dragEnter(stage);
    expect(screen.getByText("Drop new .PSD to replace")).toBeInTheDocument();
  });

  it("hides drag overlay after dragLeave resets isDragging", () => {
    renderCanvas({ hasDocument: true });
    const stage = screen.getByTestId("studio-canvas-stage");

    fireEvent.dragEnter(stage);
    expect(screen.getByText("Drop new .PSD to replace")).toBeInTheDocument();

    fireEvent.dragLeave(stage);
    expect(
      screen.queryByText("Drop new .PSD to replace"),
    ).not.toBeInTheDocument();
  });
});

describe("StudioCanvas — re-inspect button", () => {
  it("does not show re-inspect button when hasDocument is false", () => {
    renderCanvas({ hasDocument: false });
    expect(
      screen.queryByTestId("studio-reinspect-btn"),
    ).not.toBeInTheDocument();
  });

  it("shows re-inspect button when hasDocument is true", () => {
    renderCanvas({ hasDocument: true });
    const reinspectBtn = screen.getByTestId("studio-reinspect-btn");
    expect(reinspectBtn).toBeInTheDocument();
    expect(reinspectBtn).toHaveAttribute(
      "aria-label",
      "Re-inspect PSD document",
    );
  });

  it("re-inspect button calls onReinspect when clicked", () => {
    const onReinspect = vi.fn();
    renderCanvas({ hasDocument: true, onReinspect });

    fireEvent.click(screen.getByTestId("studio-reinspect-btn"));
    expect(onReinspect).toHaveBeenCalledTimes(1);
  });
});

describe("StudioCanvas — file input", () => {
  it("resets file input value after file change", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile });

    const input = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    const fakeFile = new File(["psd"], "reset.psd", {
      type: "application/octet-stream",
    });

    fireEvent.change(input, { target: { files: [fakeFile] } });
    expect(onPickFile).toHaveBeenCalledTimes(1);
    expect(onPickFile).toHaveBeenCalledWith(fakeFile);
    expect(input.value).toBe("");
  });

  it("triggers onChange twice when same file selected twice consecutively", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile });

    const input = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    const fakeFile = new File(["psd"], "repeat.psd", {
      type: "application/octet-stream",
    });

    fireEvent.change(input, { target: { files: [fakeFile] } });
    expect(onPickFile).toHaveBeenCalledTimes(1);

    // Selecting the same file again should trigger a second onChange
    // because the component resets the input value to "".
    fireEvent.change(input, { target: { files: [fakeFile] } });
    expect(onPickFile).toHaveBeenCalledTimes(2);
  });

  it("does not call onPickFile when file selection is cancelled (empty files)", () => {
    const onPickFile = vi.fn();
    renderCanvas({ onPickFile });

    const input = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;

    fireEvent.change(input, { target: { files: [] } });
    expect(onPickFile).not.toHaveBeenCalled();
    expect(input.value).toBe("");
  });
});

describe("StudioCanvas — dynamic canvas chip", () => {
  it("renders dynamic document name and dimensions when fileMeta provided", () => {
    const fileMeta: StudioFileMeta = {
      name: "test-doc.psd",
      sizeLabel: "50 MB",
      dimensions: "1920 × 1080",
    };
    renderCanvas({ hasDocument: true, fileMeta });

    const chip = screen.getByTestId("studio-canvas-chip");
    expect(chip).toBeInTheDocument();
    expect(chip).toHaveTextContent("test-doc.psd · 1920 × 1080 PX");
    expect(chip).toHaveAttribute("title", "test-doc.psd");
    expect(chip).not.toHaveTextContent("50 MB");
  });

  it("renders name only (no dimensions) when dimensions omitted", () => {
    const fileMeta: StudioFileMeta = {
      name: "only-name.psd",
      sizeLabel: "50 MB",
    };
    renderCanvas({ hasDocument: true, fileMeta });

    const chip = screen.getByTestId("studio-canvas-chip");
    expect(chip).toBeInTheDocument();
    expect(chip).toHaveTextContent("only-name.psd");
    expect(chip).not.toHaveTextContent("PX");
    expect(chip).not.toHaveTextContent("50 MB");
    expect(chip).toHaveAttribute("title", "only-name.psd");
  });

  it("falls back to default canvas chip text when fileMeta is omitted", () => {
    renderCanvas({ hasDocument: true });
    const chip = screen.getByTestId("studio-canvas-chip");
    expect(chip).toHaveTextContent("CANVAS PREVIEW · 3000 × 3000 PX");
  });
});
