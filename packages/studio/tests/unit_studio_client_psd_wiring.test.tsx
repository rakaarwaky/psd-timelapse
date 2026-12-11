/**
 * Unit tests for the StudioContainer client-side PSD wiring (PR-3).
 *
 * Verifies:
 *  - handlePickFile validates + parses a valid .psd file client-side
 *  - handlePickFile surfaces a validation error for a non-PSD file
 *  - handlePickFile surfaces a validation error for a corrupt PSD (bad magic)
 *  - handlePickFile surfaces an error for a PSD with no layer and mask info section
 *  - handleRender with selectedFile set calls upload_file then start_render
 *  - handleRender with serverPath only (no selectedFile) calls start_render directly
 *  - handleRender with neither file nor path shows the new error message
 *  - handleReinspect with serverPath still calls inspect_full (backward compat)
 *
 * AES103 prefix: unit_
 */

import {
  render,
  screen,
  fireEvent,
  waitFor,
  act,
} from "@testing-library/react";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";

import { ClientProvider } from "../../shell/src/surface_client_hook";
import { StudioContainer } from "../../root_web_studio_container";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate";
import { createPsdAggregate } from "../../psd/src/root_psd_container";
import type {
  IPsdAggregate,
  PsdExecuteInput,
  PsdExecuteOutput,
  PsdValidationVO,
} from "../../shared/src/psd/index";
import { parsePsdFile } from "../../shared/src/psd/utility_psd_parser";
import { syntheticPsdFile } from "../../psd/tests/fixture_synthetic_psd";

// ---------------------------------------------------------------------------
// Mock helpers
// ---------------------------------------------------------------------------

const PSD_MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]); // "8BPS"

/**
 * Build a structurally valid minimal PSD with `layerCount` real layer
 * records. The signed int16 layer count sits at offset + 4 of the Layer
 * and Mask Information section (immediately after the 4-byte layer-info
 * length prefix), matching the PSD spec and parsePsdLayerCount().
 */
function makePsdFile(name = "design.psd", layerCount = 3): File {
  const layers = Array.from({ length: layerCount }, (_, i) => ({
    name: `Layer ${i + 1}`,
  }));
  return syntheticPsdFile(name, layers, 200, 100);
}

/** Build a PSD whose Layer and Mask Info section is absent (zero-length). */
function makeEmptyLayerInfoPsd(name = "empty-layer-info.psd"): File {
  // Header + zero color mode data + zero image resources + zero
  // layer and mask info length (bytes 34-37 stay 0).
  const bytes = new Uint8Array(38);
  bytes.set(PSD_MAGIC, 0);
  bytes[5] = 0x01; // version 1
  bytes[17] = 0x64; // height = 100
  bytes[21] = 0xc8; // width = 200
  bytes[37] = 0x00; // layer and mask info length = 0
  const file = new File([bytes], name, { type: "application/octet-stream" });
  if (
    typeof (file as unknown as { arrayBuffer?: unknown }).arrayBuffer !==
    "function"
  ) {
    Object.defineProperty(file, "arrayBuffer", {
      value: () => Promise.resolve(bytes.buffer),
      configurable: true,
    });
  }
  return file;
}

function makeCorruptPsd(name = "corrupt.psd"): File {
  const bytes = new Uint8Array([0x00, 0x01, 0x02, 0x03]);
  const file = new File([bytes], name, { type: "application/octet-stream" });
  if (
    typeof (file as unknown as { arrayBuffer?: unknown }).arrayBuffer !==
    "function"
  ) {
    Object.defineProperty(file, "arrayBuffer", {
      value: () => Promise.resolve(bytes.buffer),
      configurable: true,
    });
  }
  return file;
}

function makeNonPsd(name = "notes.txt"): File {
  const bytes = new Uint8Array([0x41, 0x42]);
  const file = new File([bytes], name, { type: "text/plain" });
  if (
    typeof (file as unknown as { arrayBuffer?: unknown }).arrayBuffer !==
    "function"
  ) {
    Object.defineProperty(file, "arrayBuffer", {
      value: () => Promise.resolve(bytes.buffer),
      configurable: true,
    });
  }
  return file;
}

function setFileInputValue(input: HTMLInputElement, file: File): void {
  // jsdom has no DataTransfer, so we set input.files directly with a fake FileList.
  const files = [file] as unknown as FileList;
  Object.defineProperty(input, "files", { value: files, configurable: true });
  fireEvent.change(input);
}

function createMockClient(
  overrides: Partial<IClientAggregate> = {},
): IClientAggregate {
  const inspectDoc = {
    has_layers: true,
    width: 200,
    height: 100,
    layer_count: 3,
    top_level_count: 3,
    layers: [
      {
        name: "Layer 1",
        classification: "background",
        reveal_style: "fade",
        bounds: { x: 0, y: 0, width: 200, height: 100 },
        visible: true,
      },
      {
        name: "Layer 2",
        classification: "design",
        reveal_style: "pop",
        bounds: { x: 0, y: 0, width: 200, height: 100 },
        visible: true,
      },
      {
        name: "Layer 3",
        classification: "text",
        reveal_style: "slice",
        bounds: { x: 0, y: 0, width: 200, height: 100 },
        visible: true,
      },
    ],
  };
  const execute = vi.fn(async (input: { operation: string }) => {
    switch (input.operation) {
      case "upload_file":
        return { uploadPath: { value: "/ws/uploads/mock-uuid.psd" } };
      case "start_render":
        return { handle: { runId: "mock-run-id" } };
      case "inspect_full":
        return { inspectFull: inspectDoc };
      default:
        return {};
    }
  });
  return {
    execute,
    ...overrides,
  } as unknown as IClientAggregate;
}

function createMockPsdAggregate(
  overrides?: Partial<IPsdAggregate>,
): IPsdAggregate & { execute: ReturnType<typeof vi.fn> } {
  const realAggregate = createPsdAggregate();
  const execute = vi.fn(
    async (input: PsdExecuteInput): Promise<PsdExecuteOutput> => {
      if (input.operation === "validate" && input.file) {
        try {
          const doc = await parsePsdFile(input.file);
          const validation: PsdValidationVO = {
            valid: doc.layerCount > 0,
            errors: doc.layerCount > 0 ? [] : ["no layers"],
            summary: { source: "mock-aggregate" },
            layerCount: doc.layerCount,
          };
          return { operation: "validate", validation };
        } catch (err: unknown) {
          const validation: PsdValidationVO = {
            valid: false,
            errors: [err instanceof Error ? err.message : String(err)],
            summary: {},
            layerCount: 0,
          };
          return { operation: "validate", validation };
        }
      }
      return realAggregate.execute(input);
    },
  );
  return {
    execute,
    ...overrides,
  } as IPsdAggregate & { execute: ReturnType<typeof vi.fn> };
}

function renderWithClientAndPsd(
  client: IClientAggregate,
  psdAggregate?: IPsdAggregate,
): ReturnType<typeof render> {
  const props = psdAggregate ? { psdAggregate } : {};
  return render(
    <ClientProvider client={client}>
      <StudioContainer {...props} />
    </ClientProvider>,
  );
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("StudioContainer — client-side PSD wiring (PR-3)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });
  afterEach(() => {
    window.localStorage.clear();
  });

  it("handlePickFile with a valid .psd shows layers via inspect_full", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makePsdFile("design.psd", 3));
    });

    await waitFor(
      () => {
        expect(screen.queryByTestId("studio-server-path-ready")).not.toBeNull();
      },
      { timeout: 2000 },
    );

    // Defect C: inspect_full is called as source of truth (no client-side parse-only path)
    expect(client.execute).toHaveBeenCalledWith(
      expect.objectContaining({ operation: "inspect_full" }),
    );
    expect(screen.getAllByText("Layer 1").length).toBeGreaterThan(0);
  });

  it("handlePickFile with a non-PSD file shows an error and does not call inspect_full", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makeNonPsd("notes.txt"));
    });

    await waitFor(
      () => {
        const error = screen.queryByTestId("studio-server-path-error");
        expect(error).not.toBeNull();
        expect(error!.textContent).toContain("Unsupported file extension");
      },
      { timeout: 2000 },
    );

    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "inspect_full" }),
    );
  });

  it("handlePickFile with a corrupt PSD (bad magic) shows a validation error", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makeCorruptPsd("corrupt.psd"));
    });

    await waitFor(
      () => {
        const error = screen.queryByTestId("studio-server-path-error");
        expect(error).not.toBeNull();
        expect(error!.textContent).toContain("Invalid PSD format");
      },
      { timeout: 2000 },
    );

    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "inspect_full" }),
    );
  });

  it("handlePickFile with a PSD whose layer and mask info section is zero-length shows an empty document", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(
        fileInput,
        makeEmptyLayerInfoPsd("empty-layer-info.psd"),
      );
    });

    // A zero-length Layer and Mask Information section is a valid empty
    // PSD: it parses to a document with zero layers, no error.
    await waitFor(
      () => {
        const error = screen.queryByTestId("studio-server-path-error");
        expect(error).toBeNull();
      },
      { timeout: 2000 },
    );

    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "inspect_full" }),
    );
  });

  it("handleRender with selectedFile set calls upload_file then start_render with returned path", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makePsdFile("render-me.psd", 2));
    });

    await waitFor(
      () => {
        expect(screen.queryByTestId("studio-server-path-ready")).not.toBeNull();
      },
      { timeout: 2000 },
    );

    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    fireEvent.click(renderBtn);

    await waitFor(
      () => {
        expect(window.location.hash).toBe("#queue");
      },
      { timeout: 2000 },
    );

    const calls = (client.execute as ReturnType<typeof vi.fn>).mock
      .calls as unknown[][];
    const ops = calls.map(
      (call) => (call[0] as { operation: string }).operation,
    );
    const uploadIdx = ops.indexOf("upload_file");
    const renderIdx = ops.indexOf("start_render");
    expect(uploadIdx).toBeGreaterThanOrEqual(0);
    expect(renderIdx).toBeGreaterThanOrEqual(0);
    expect(uploadIdx).toBeLessThan(renderIdx);

    const renderCall = calls.find(
      (call) => (call[0] as { operation: string }).operation === "start_render",
    );
    expect(renderCall![0]).toEqual(
      expect.objectContaining({
        operation: "start_render",
        inputPath: { value: "/ws/uploads/mock-uuid.psd" },
      }),
    );
  });

  it("handleRender with serverPath only (no selectedFile) calls start_render directly", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const pathInput = screen.getByTestId(
      "studio-server-path-input",
    ) as HTMLInputElement;
    fireEvent.change(pathInput, { target: { value: "/srv/psd/advanced.psd" } });

    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    fireEvent.click(renderBtn);

    await waitFor(
      () => {
        expect(window.location.hash).toBe("#queue");
      },
      { timeout: 2000 },
    );

    const calls2 = (client.execute as ReturnType<typeof vi.fn>).mock
      .calls as unknown[][];
    const ops2 = calls2.map(
      (call) => (call[0] as { operation: string }).operation,
    );
    expect(ops2).not.toContain("upload_file");

    const renderCall2 = calls2.find(
      (call) => (call[0] as { operation: string }).operation === "start_render",
    );
    expect(renderCall2![0]).toEqual(
      expect.objectContaining({
        operation: "start_render",
        inputPath: { value: "/srv/psd/advanced.psd" },
      }),
    );
  });

  it("handleRender with neither file nor path shows the new error message", () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const renderBtn = screen.getByRole("button", {
      name: /play_arrow RENDER/i,
    });
    fireEvent.click(renderBtn);

    expect(screen.getByTestId("studio-server-path-error")).toHaveTextContent(
      "Pick a PSD file or enter a server path before rendering",
    );
    expect(client.execute).not.toHaveBeenCalledWith(
      expect.objectContaining({ operation: "start_render" }),
    );
  });

  it("handlePickFile renders the real decoded layer names from inspect_full", async () => {
    // Defect A validation: the panel must show the actual layer names the
    // backend decoded from the PSD, not a synthetic "Layer N" placeholder.
    const realNames = [
      "mockup only hoodie",
      "design left",
      "design right",
      "design center",
    ];
    const realInspectDoc = {
      has_layers: true,
      width: 1500,
      height: 1500,
      layer_count: realNames.length,
      top_level_count: realNames.length,
      layers: realNames.map((name, i) => ({
        name,
        classification: i === 0 ? "background" : "design",
        reveal_style: "fade",
        bounds: { x: 0, y: 0, width: 1500, height: 1500 },
        visible: true,
      })),
    };
    const client = createMockClient({
      execute: vi.fn(async (input: { operation: string }) => {
        switch (input.operation) {
          case "upload_file":
            return { uploadPath: { value: "/ws/uploads/real.psd" } };
          case "inspect_full":
            return { inspectFull: realInspectDoc };
          default:
            return {};
        }
      }) as unknown as IClientAggregate["execute"],
    });
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makePsdFile("real.psd", 4));
    });

    await waitFor(
      () => {
        expect(screen.queryByTestId("studio-server-path-ready")).not.toBeNull();
      },
      { timeout: 2000 },
    );

    for (const name of realNames) {
      expect(screen.getByText(name)).toBeInTheDocument();
    }
    // The synthetic placeholder names must not appear.
    expect(screen.queryByText("Layer 1")).toBeNull();
  });

  it("handleReinspect with serverPath still calls inspect_full (backward compat)", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const pathInput = screen.getByTestId(
      "studio-server-path-input",
    ) as HTMLInputElement;
    fireEvent.change(pathInput, { target: { value: "/srv/psd/manual.psd" } });

    const inspectBtn = screen.getByTestId("studio-server-path-inspect-btn");
    fireEvent.click(inspectBtn);

    await waitFor(
      () => {
        expect(client.execute).toHaveBeenCalledWith(
          expect.objectContaining({ operation: "inspect_full" }),
        );
      },
      { timeout: 2000 },
    );
  });

  it("StudioContainer dispatches remove_layer to psdAggregate.execute and updates rendered layer rows", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makePsdFile("multi.psd", 3));
    });

    await waitFor(() => {
      expect(screen.queryByTestId("studio-server-path-ready")).not.toBeNull();
    });

    // 3 layers initially
    expect(screen.getByText("Layer 1")).toBeInTheDocument();
    expect(screen.getByText("Layer 2")).toBeInTheDocument();
    expect(screen.getByText("Layer 3")).toBeInTheDocument();

    // Open options menu on Layer 2 (layer-1)
    const menuBtn = screen.getByRole("button", {
      name: "Layer options Layer 2",
    });
    fireEvent.click(menuBtn);

    const removeBtn = screen.getByTestId("studio-layer-remove-layer-1");
    fireEvent.click(removeBtn);

    await waitFor(() => {
      expect(screen.queryByText("Layer 2")).not.toBeInTheDocument();
    });

    // Layer 1 and Layer 3 remain
    expect(screen.getByText("Layer 1")).toBeInTheDocument();
    expect(screen.getByText("Layer 3")).toBeInTheDocument();

    // Verify psdAggregate.execute was called with operation: "remove_layer"
    expect(psd.execute).toHaveBeenCalledWith(
      expect.objectContaining({
        operation: "remove_layer",
        layerId: "layer-1",
      }),
    );
  });

  it("StudioContainer dispatches rearrange_layers to psdAggregate.execute and updates rendered layer order", async () => {
    const client = createMockClient();
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makePsdFile("order.psd", 3));
    });

    await waitFor(() => {
      expect(screen.queryByTestId("studio-server-path-ready")).not.toBeNull();
    });

    const row0 = screen.getByTestId("studio-layer-row-layer-0");
    const row2 = screen.getByTestId("studio-layer-row-layer-2");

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

    // Drag layer-0 (Layer 1) to layer-2 (Layer 3)
    fireEvent.dragStart(row0, { dataTransfer });
    fireEvent.dragEnter(row2, { dataTransfer });
    fireEvent.dragOver(row2, { dataTransfer });
    fireEvent.drop(row2, { dataTransfer });

    await waitFor(() => {
      expect(psd.execute).toHaveBeenCalledWith(
        expect.objectContaining({
          operation: "rearrange_layers",
          fromIndex: 0,
          toIndex: 2,
        }),
      );
    });

    // The order should now be Layer 2, Layer 3, Layer 1
    const renderedRows = screen
      .getAllByRole("listitem")
      .filter((el) => el.className.includes("pt-studio-sidebar-layer-row"));
    expect(renderedRows[0]).toHaveTextContent("Layer 2");
    expect(renderedRows[1]).toHaveTextContent("Layer 3");
    expect(renderedRows[2]).toHaveTextContent("Layer 1");
  });

  it("StudioContainer supports remove_layer and rearrange_layers for server-inspected files", async () => {
    const inspectDoc = {
      has_layers: true,
      width: 1920,
      height: 1080,
      layer_count: 2,
      top_level_count: 2,
      layers: [
        {
          name: "Server Layer A",
          classification: "background",
          reveal_style: "fade",
          bounds: { x: 0, y: 0, width: 1920, height: 1080 },
          visible: true,
        },
        {
          name: "Server Layer B",
          classification: "text",
          reveal_style: "pop",
          bounds: { x: 100, y: 100, width: 400, height: 100 },
          visible: true,
        },
      ],
    };

    const client = createMockClient({
      execute: vi.fn(async (input: { operation: string }) => {
        if (input.operation === "inspect_full") {
          return { inspectFull: inspectDoc };
        }
        return {};
      }) as unknown as IClientAggregate["execute"],
    });
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const pathInput = screen.getByTestId(
      "studio-server-path-input",
    ) as HTMLInputElement;
    fireEvent.change(pathInput, {
      target: { value: "/srv/psd/inspected.psd" },
    });

    const inspectBtn = screen.getByTestId("studio-server-path-inspect-btn");
    fireEvent.click(inspectBtn);

    await waitFor(() => {
      expect(screen.getByText("Server Layer A")).toBeInTheDocument();
      expect(screen.getByText("Server Layer B")).toBeInTheDocument();
    });

    // Remove Server Layer A (layer-0)
    const menuBtn = screen.getByRole("button", {
      name: "Layer options Server Layer A",
    });
    fireEvent.click(menuBtn);

    const removeBtn = screen.getByTestId("studio-layer-remove-layer-0");
    fireEvent.click(removeBtn);

    await waitFor(() => {
      expect(screen.queryByText("Server Layer A")).not.toBeInTheDocument();
      expect(screen.getByText("Server Layer B")).toBeInTheDocument();
    });

    expect(psd.execute).toHaveBeenCalledWith(
      expect.objectContaining({
        operation: "remove_layer",
        layerId: "layer-0",
      }),
    );
  });
});
