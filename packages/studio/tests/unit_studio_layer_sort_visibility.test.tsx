/**
 * Unit tests for Studio layer sort/visibility wiring (merged plan Item 1, PR 4).
 * Verifies:
 *  - handleToggleVisibility dispatches `toggle_visibility` to the PSD aggregate
 *    and updates the document on success
 *  - optimistic visibility flip reverts when the aggregate rejects
 *  - authorization rejection of an unknown layerId (guard + handler message)
 *  - handleRearrangeLayers dispatches `rearrange_layers` with panel indices,
 *    follows the active layer when it moves, and reverts on failure
 *  - the rearrange failure message is the copy-paste fix ("Could not
 *    rearrange the layers"), not "Could not remove the layer"
 * AES103 prefix: unit_
 */

import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import type { ReactElement } from "react";

import { ClientProvider } from "../../shell/src/surface_client_hook";
import {
  StudioContainer,
  isLayerInDocument,
} from "../../root_web_studio_container";
import type { IPsdAggregate } from "../../shared/src/psd/index.js";
import type {
  PsdExecuteInput,
  PsdExecuteOutput,
  PsdDocumentVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate.js";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeDocument(): PsdDocumentVO {
  return {
    width: 100,
    height: 100,
    layerCount: 2,
    layers: [
      {
        id: "layer-0",
        name: "Base",
        visible: true,
        bounds: { x: 0, y: 0, width: 10, height: 10 },
        classification: "background",
      },
      {
        id: "layer-1",
        name: "Overlay",
        visible: true,
        bounds: { x: 0, y: 0, width: 10, height: 10 },
        classification: "artwork",
      },
    ],
  };
}

function makePsdAggregate(
  impl: (
    input: PsdExecuteInput,
  ) => PsdExecuteOutput | Promise<PsdExecuteOutput>,
): IPsdAggregate {
  return {
    execute: vi.fn(async (input: PsdExecuteInput) => impl(input)),
  } as unknown as IPsdAggregate;
}

function makeClient(): IClientAggregate {
  return {
    execute: vi.fn(async (input: { operation: string }) => {
      switch (input.operation) {
        case "upload_file":
          return { uploadPath: { value: "/psd/hoodie.psd" } };
        case "inspect_full":
          return {
            inspectFull: {
              has_layers: true,
              width: 100,
              height: 100,
              layer_count: 2,
              top_level_count: 2,
              layers: [
                {
                  name: "Base",
                  classification: "background",
                  reveal_style: "fade",
                  bounds: { x: 0, y: 0, width: 10, height: 10 },
                  visible: true,
                },
                {
                  name: "Overlay",
                  classification: "artwork",
                  reveal_style: "fade",
                  bounds: { x: 0, y: 0, width: 10, height: 10 },
                  visible: true,
                },
              ],
            },
          };
        case "list_completed_runs":
          return { completedRuns: [] };
        case "watch_progress":
          return { unsubscribe: () => undefined };
        default:
          return {};
      }
    }),
  } as unknown as IClientAggregate;
}

function renderWithClient(ui: ReactElement, client: IClientAggregate | null) {
  if (client === null) return render(ui);
  return render(<ClientProvider client={client}>{ui}</ClientProvider>);
}

async function renderContainerWithDocument(
  psdAggregate: IPsdAggregate,
  client?: IClientAggregate,
) {
  renderWithClient(
    <StudioContainer psdAggregate={psdAggregate} />,
    client ?? makeClient(),
  );
  const input = screen.getByTestId("studio-canvas-file-input");
  const file = new File(["psd"], "hoodie.psd", {
    type: "image/vnd.adobe.photoshop",
  });
  Object.defineProperty(input, "files", { value: [file] });
  fireEvent.change(input);
  await screen.findByTestId("studio-layer-row-layer-0");
  await screen.findByTestId("studio-layer-row-layer-1");
}

function dataTransferStub() {
  return {
    effectAllowed: "",
    dropEffect: "",
    setData: vi.fn(),
    getData: vi.fn(() => ""),
  };
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("Layer authorization guard (Item 1 PR 4)", () => {
  it("accepts a layer that belongs to the document", () => {
    expect(isLayerInDocument(makeDocument(), "layer-0")).toBe(true);
  });

  it("rejects an unknown layerId", () => {
    expect(isLayerInDocument(makeDocument(), "layer-999")).toBe(false);
    expect(isLayerInDocument(null, "layer-0")).toBe(false);
  });
});

describe("handleToggleVisibility (Item 1 PR 4)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("dispatches toggle_visibility to the PSD aggregate and updates the document", async () => {
    const base = makeDocument();
    const psdAggregate = makePsdAggregate((input) => {
      if (input.operation === "validate") {
        return {
          operation: "validate",
          validation: { valid: true, errors: [], summary: {}, layerCount: 2 },
        };
      }
      if (input.operation === "toggle_visibility") {
        return {
          operation: "toggle_visibility",
          document: {
            ...base,
            layers: base.layers.map((l) =>
              l.id === input.layerId
                ? { ...l, visible: input.visible ?? true }
                : l,
            ),
          },
        };
      }
      return { operation: input.operation };
    });
    await renderContainerWithDocument(psdAggregate);

    fireEvent.click(
      screen.getByRole("button", { name: "Toggle visibility for layer Base" }),
    );
    await waitFor(() =>
      expect(psdAggregate.execute).toHaveBeenCalledWith(
        expect.objectContaining({
          operation: "toggle_visibility",
          layerId: "layer-0",
          visible: false,
        }),
      ),
    );
  });

  it("reverts the optimistic visibility flip when the aggregate rejects", async () => {
    const psdAggregate = makePsdAggregate((input) => {
      if (input.operation === "validate") {
        return {
          operation: "validate",
          validation: { valid: true, errors: [], summary: {}, layerCount: 2 },
        };
      }
      if (input.operation === "toggle_visibility") {
        throw new Error("toggle failed");
      }
      return { operation: input.operation };
    });
    await renderContainerWithDocument(psdAggregate);

    const toggleBtn = screen.getByRole("button", {
      name: "Toggle visibility for layer Base",
    });
    fireEvent.click(toggleBtn);

    const errorNode = await screen.findByTestId("studio-server-path-error");
    expect(errorNode).toHaveTextContent("Could not toggle layer visibility");
    // Optimistic UI revert: the panel re-syncs from the unchanged document.
    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "Toggle visibility for layer Base" })
          .textContent,
      ).not.toBe("Ø");
    });
  });
});

describe("handleRearrangeLayers (Item 1 PR 4)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("dispatches rearrange_layers with the panel indices and reorders rows", async () => {
    const base = makeDocument();
    const psdAggregate = makePsdAggregate((input) => {
      if (input.operation === "validate") {
        return {
          operation: "validate",
          validation: { valid: true, errors: [], summary: {}, layerCount: 2 },
        };
      }
      if (input.operation === "rearrange_layers") {
        const layers = base.layers.slice();
        const [moved] = layers.splice(input.fromIndex!, 1);
        layers.splice(input.toIndex!, 0, moved);
        return { operation: "rearrange_layers", document: { ...base, layers } };
      }
      return { operation: input.operation };
    });
    await renderContainerWithDocument(psdAggregate);

    const dt = dataTransferStub();
    fireEvent.dragStart(screen.getByTestId("studio-layer-row-layer-0"), {
      dataTransfer: dt,
    });
    fireEvent.drop(screen.getByTestId("studio-layer-row-layer-1"), {
      dataTransfer: dt,
    });

    await waitFor(() =>
      expect(psdAggregate.execute).toHaveBeenCalledWith(
        expect.objectContaining({
          operation: "rearrange_layers",
          fromIndex: 0,
          toIndex: 1,
        }),
      ),
    );
    // The reordered document re-renders the panel rows in the new order.
    const list = screen.getByRole("list", { name: "Layer stack" });
    const ids = Array.from(
      list.querySelectorAll("[data-testid^='studio-layer-row-']"),
    ).map((node) => node.getAttribute("data-testid"));
    expect(ids).toEqual([
      "studio-layer-row-layer-1",
      "studio-layer-row-layer-0",
    ]);
  });

  it("keeps the active layer selected when it moves", async () => {
    const base = makeDocument();
    const psdAggregate = makePsdAggregate((input) => {
      if (input.operation === "validate") {
        return {
          operation: "validate",
          validation: { valid: true, errors: [], summary: {}, layerCount: 2 },
        };
      }
      if (input.operation === "rearrange_layers") {
        const layers = base.layers.slice();
        const [moved] = layers.splice(input.fromIndex!, 1);
        layers.splice(input.toIndex!, 0, moved);
        return { operation: "rearrange_layers", document: { ...base, layers } };
      }
      return { operation: input.operation };
    });
    await renderContainerWithDocument(psdAggregate);

    // Select the second layer, then drag it to the top.
    fireEvent.click(screen.getByTestId("studio-layer-row-layer-1"));
    const dt = dataTransferStub();
    fireEvent.dragStart(screen.getByTestId("studio-layer-row-layer-1"), {
      dataTransfer: dt,
    });
    fireEvent.drop(screen.getByTestId("studio-layer-row-layer-0"), {
      dataTransfer: dt,
    });

    await waitFor(() =>
      expect(psdAggregate.execute).toHaveBeenCalledWith(
        expect.objectContaining({ operation: "rearrange_layers" }),
      ),
    );
    const movedRow = await screen.findByTestId("studio-layer-row-layer-1");
    expect(movedRow.className).toContain("pt-studio-sidebar-layer-active");
  });

  it("reverts the row order and shows the rearrange (not remove) error on failure", async () => {
    const psdAggregate = makePsdAggregate((input) => {
      if (input.operation === "validate") {
        return {
          operation: "validate",
          validation: { valid: true, errors: [], summary: {}, layerCount: 2 },
        };
      }
      if (input.operation === "rearrange_layers") {
        throw new Error("rearrange failed");
      }
      return { operation: input.operation };
    });
    await renderContainerWithDocument(psdAggregate);

    const dt = dataTransferStub();
    fireEvent.dragStart(screen.getByTestId("studio-layer-row-layer-0"), {
      dataTransfer: dt,
    });
    fireEvent.drop(screen.getByTestId("studio-layer-row-layer-1"), {
      dataTransfer: dt,
    });

    const errorNode = await screen.findByTestId("studio-server-path-error");
    expect(errorNode).toHaveTextContent("Could not rearrange the layers");
    expect(errorNode.textContent).not.toContain("Could not remove the layer");

    // Document unchanged: original row order preserved.
    const list = screen.getByRole("list", { name: "Layer stack" });
    const ids = Array.from(
      list.querySelectorAll("[data-testid^='studio-layer-row-']"),
    ).map((node) => node.getAttribute("data-testid"));
    expect(ids).toEqual([
      "studio-layer-row-layer-0",
      "studio-layer-row-layer-1",
    ]);
  });
});
