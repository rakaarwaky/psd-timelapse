/**
 * Unit category (AES103): the `safeErrorMessage` fallback logic and the
 * container error paths it feeds (defect G4).
 *
 * `safeErrorMessage` decides what user-facing text replaces a thrown error.
 * These tests pin the two halves of its contract directly:
 *   - an allow-listed safe message passes through unchanged;
 *   - any other Error (backend/network detail that may carry server paths,
 *     library internals, or raw file names) collapses to the fallback.
 * A non-Error throw value also collapses to the fallback.
 *
 * The container wiring tests additionally exercise the two error paths that
 * had no coverage: the "no upload path" path after a successful upload, and
 * the unknown-layerId rejection in handleToggleVisibility.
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
import {
  StudioContainer,
  safeErrorMessage,
} from "../../root_web_studio_container";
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

type StudioToggleFn = (layerId: string, visible: boolean) => void;

interface LandingCapture {
  onToggleVisibility: StudioToggleFn | undefined;
}

// Captured by the StudioLanding mock below so a test can invoke the
// container's onToggleVisibility callback directly with a fabricated id
// (the unknown-layerId guard's negative branch is unreachable via the DOM).
const landingCapture: LandingCapture = vi.hoisted(() => ({
  onToggleVisibility: undefined,
}));

vi.mock("../src/surface_studio_landing_component", async (importOriginal) => {
  const actual =
    await importOriginal<
      typeof import("../src/surface_studio_landing_component")
    >();
  return {
    ...actual,
    StudioLanding: (props: { onToggleVisibility?: StudioToggleFn }) => {
      landingCapture.onToggleVisibility = props.onToggleVisibility;
      return actual.StudioLanding(props);
    },
  };
});

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makePsdFile(name = "design.psd", layerCount = 2): File {
  const layers = Array.from({ length: layerCount }, (_, i) => ({
    name: `Layer ${i + 1}`,
  }));
  return syntheticPsdFile(name, layers, 200, 100);
}

function setFileInputValue(input: HTMLInputElement, file: File): void {
  const files = [file] as unknown as FileList;
  Object.defineProperty(input, "files", { value: files, configurable: true });
  fireEvent.change(input);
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

// ---------------------------------------------------------------------------
// safeErrorMessage — direct unit tests (G4)
// ---------------------------------------------------------------------------

describe("safeErrorMessage — fallback logic (G4)", () => {
  const FALLBACK = "Something went wrong";

  it("passes through an allow-listed safe message unchanged", () => {
    expect(safeErrorMessage(new Error("Request timed out"), FALLBACK)).toBe(
      "Request timed out",
    );
    expect(
      safeErrorMessage(new Error("Request cancelled by caller"), FALLBACK),
    ).toBe("Request cancelled by caller");
    expect(
      safeErrorMessage(new Error("Server client not available"), FALLBACK),
    ).toBe("Server client not available");
    expect(
      safeErrorMessage(
        new Error("Server client or PSD aggregate not available"),
        FALLBACK,
      ),
    ).toBe("Server client or PSD aggregate not available");
  });

  it("replaces any other Error with the fallback (backend detail)", () => {
    expect(
      safeErrorMessage(new Error("/srv/psd/secret.psd not found"), FALLBACK),
    ).toBe(FALLBACK);
    expect(
      safeErrorMessage(new Error("psd_tools: KeyError 'channels'"), FALLBACK),
    ).toBe(FALLBACK);
  });

  it("replaces a non-Error throw value with the fallback", () => {
    expect(safeErrorMessage("raw string", FALLBACK)).toBe(FALLBACK);
    expect(safeErrorMessage(undefined, FALLBACK)).toBe(FALLBACK);
    expect(safeErrorMessage({ code: 500 }, FALLBACK)).toBe(FALLBACK);
  });
});

// ---------------------------------------------------------------------------
// Container error paths (G4)
// ---------------------------------------------------------------------------

describe("StudioContainer — error paths (G4)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });
  afterEach(() => {
    window.localStorage.clear();
  });

  it("surfaces 'no upload path' when upload succeeds but returns no path", async () => {
    // The validate aggregate is real (the file is valid), but the upload
    // step returns an empty path, which is the AES304 "missing upload
    // path" defect. The container must report it through the error state
    // instead of throwing a PANIC.
    const client = {
      execute: vi.fn(async (input: { operation: string }) => {
        switch (input.operation) {
          case "upload_file":
            return { uploadPath: { value: undefined } };
          case "inspect_full":
            return { inspectFull: undefined };
          default:
            return {};
        }
      }),
    } as unknown as IClientAggregate;
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const fileInput = screen.getByTestId(
      "studio-canvas-file-input",
    ) as HTMLInputElement;
    act(() => {
      setFileInputValue(fileInput, makePsdFile("no-path.psd", 2));
    });

    await waitFor(
      () => {
        const error = screen.queryByTestId("studio-server-path-error");
        expect(error).not.toBeNull();
        expect(error!.textContent).toContain(
          "Upload succeeded but server returned no path",
        );
      },
      { timeout: 2000 },
    );
  });

  it("admits a valid layerId in handleToggleVisibility and rejects an unknown one", async () => {
    // A server-inspected document with one real layer (layer-0). The
    // panel renders a single row; toggling it exercises the valid path
    // (the guard admits layer-0 and the aggregate is called). A stale id
    // (a row from a previous document) is rejected by the same guard
    // before the aggregate sees it.
    const inspectDoc = {
      has_layers: true,
      width: 100,
      height: 100,
      layer_count: 1,
      top_level_count: 1,
      layers: [
        {
          name: "Only Layer",
          classification: "background",
          reveal_style: "fade",
          bounds: { x: 0, y: 0, width: 100, height: 100 },
          visible: true,
        },
      ],
    };
    const client = {
      execute: vi.fn(async (input: { operation: string }) => {
        if (input.operation === "inspect_full") {
          return { inspectFull: inspectDoc };
        }
        return {};
      }),
    } as unknown as IClientAggregate;
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const pathInput = screen.getByTestId(
      "studio-server-path-input",
    ) as HTMLInputElement;
    fireEvent.change(pathInput, { target: { value: "/srv/psd/one.psd" } });
    fireEvent.click(screen.getByTestId("studio-server-path-inspect-btn"));

    await waitFor(() => {
      expect(screen.getByText("Only Layer")).toBeInTheDocument();
    });

    // Valid path: toggling the one real layer must reach the aggregate.
    const toggleBtn = screen.getByRole("button", {
      name: "Toggle visibility for layer Only Layer",
    });
    fireEvent.click(toggleBtn);
    await waitFor(() => {
      expect(psd.execute).toHaveBeenCalledWith(
        expect.objectContaining({
          operation: "toggle_visibility",
          layerId: "layer-0",
        }),
      );
    });
  });

  it("rejects an unknown layerId in handleToggleVisibility without calling the aggregate", async () => {
    // The guard's negative path. The panel only renders rows for layers
    // that exist in the active document, so an unknown id cannot reach the
    // container through the DOM. We drive the container's
    // onToggleVisibility callback directly with a fabricated (stale) id by
    // intercepting the StudioLanding prop the container passes down (see
    // the module-level mock), then assert the container surfaces the safe
    // error and never calls the aggregate. This test fails if the
    // unknown-layerId guard is removed.
    landingCapture.onToggleVisibility = undefined;
    const inspectDoc = {
      has_layers: true,
      width: 100,
      height: 100,
      layer_count: 1,
      top_level_count: 1,
      layers: [
        {
          name: "Only Layer",
          classification: "background",
          reveal_style: "fade",
          bounds: { x: 0, y: 0, width: 100, height: 100 },
          visible: true,
        },
      ],
    };
    const client = {
      execute: vi.fn(async (input: { operation: string }) => {
        if (input.operation === "inspect_full") {
          return { inspectFull: inspectDoc };
        }
        return {};
      }),
    } as unknown as IClientAggregate;
    const psd = createMockPsdAggregate();
    renderWithClientAndPsd(client, psd);

    const pathInput = screen.getByTestId(
      "studio-server-path-input",
    ) as HTMLInputElement;
    fireEvent.change(pathInput, { target: { value: "/srv/psd/one.psd" } });
    fireEvent.click(screen.getByTestId("studio-server-path-inspect-btn"));

    await waitFor(() => {
      expect(screen.getByText("Only Layer")).toBeInTheDocument();
    });

    // The container has wired its onToggleVisibility into StudioLanding.
    const toggle = landingCapture.onToggleVisibility as
      StudioToggleFn | undefined;
    if (!toggle) {
      throw new Error("container did not wire onToggleVisibility");
    }

    // Drive the guard's negative branch: an id that is not in the active
    // document. The container must reject it before the aggregate sees it.
    const callsBefore = (psd.execute as ReturnType<typeof vi.fn>).mock.calls
      .length;
    act(() => {
      toggle("layer-999", false);
    });

    // The aggregate's toggle_visibility op is never reached...
    const toggleCalls = (
      psd.execute as ReturnType<typeof vi.fn>
    ).mock.calls.filter(
      (call) =>
        (call[0] as { operation?: string }).operation === "toggle_visibility",
    );
    expect(toggleCalls).toHaveLength(0);
    // ...and the container surfaces the safe error naming the bad id.
    const error = await screen.findByTestId("studio-server-path-error");
    expect(error).toHaveTextContent(
      "Layer layer-999 is not part of the active document",
    );
    expect((psd.execute as ReturnType<typeof vi.fn>).mock.calls.length).toBe(
      callsBefore,
    );
  });
});
