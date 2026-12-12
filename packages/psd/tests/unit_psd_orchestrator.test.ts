/**
 * Unit tests for PsdOrchestrator: single dispatch over operation.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { PsdOrchestrator } from "../src/agent_psd_orchestrator.js";
import { PsdValidationError } from "../../shared/src/psd/taxonomy_psd_error.js";
import type { IPsdValidateProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { IPsdLayerRearrangeProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { IPsdLayerVisibilityProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { IPsdLayerRemoveProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { PsdExecuteInput } from "../../shared/src/psd/taxonomy_psd_vo.js";

function makeDeps(
  overrides: {
    validate?: Partial<IPsdValidateProtocol>;
    rearrange?: Partial<IPsdLayerRearrangeProtocol>;
    visibility?: Partial<IPsdLayerVisibilityProtocol>;
    remove?: Partial<IPsdLayerRemoveProtocol>;
  } = {},
) {
  const validate: IPsdValidateProtocol = {
    validatePsdFile: vi.fn().mockResolvedValue({
      valid: true,
      errors: [],
      summary: {},
      layerCount: 2,
    }),
    validatePsdDocument: vi.fn().mockReturnValue({
      valid: true,
      errors: [],
      summary: {},
      layerCount: 2,
    }),
    parsePsdFile: vi
      .fn()
      .mockResolvedValue({ layers: [], layerCount: 0 } as never),
    ...overrides.validate,
  };
  const rearrange: IPsdLayerRearrangeProtocol = {
    rearrangeLayers: vi.fn().mockImplementation((document) => document),
    ...overrides.rearrange,
  };
  const visibility: IPsdLayerVisibilityProtocol = {
    toggleVisibility: vi.fn().mockImplementation((document) => document),
    ...overrides.visibility,
  };
  const remove: IPsdLayerRemoveProtocol = {
    removeLayer: vi.fn().mockImplementation((document) => document),
    ...overrides.remove,
  };
  return { validate, rearrange, visibility, remove };
}

function input(
  operation: PsdExecuteInput["operation"],
  rest: Partial<PsdExecuteInput> = {},
): PsdExecuteInput {
  return { operation, ...rest } as PsdExecuteInput;
}

describe("PsdOrchestrator", () => {
  it("dispatches validate to the validate protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(
      input("validate", { file: new File([], "a.psd") }),
    );
    expect(deps.validate.validatePsdFile).toHaveBeenCalled();
    expect(out.operation).toBe("validate");
  });

  it("dispatches rearrange_layers to the rearrange protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    await orchestrator.execute(
      input("rearrange_layers", { document: doc, fromIndex: 0, toIndex: 1 }),
    );
    expect(deps.rearrange.rearrangeLayers).toHaveBeenCalledWith(
      doc,
      { value: 0 },
      { value: 1 },
    );
  });

  it("dispatches toggle_visibility to the visibility protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    await orchestrator.execute(
      input("toggle_visibility", {
        document: doc,
        layerId: "layer-0",
        visible: false,
      }),
    );
    expect(deps.visibility.toggleVisibility).toHaveBeenCalledWith(
      doc,
      { value: "layer-0" },
      false,
    );
  });

  it("dispatches remove_layer to the remove protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    await orchestrator.execute(
      input("remove_layer", { document: doc, layerId: "layer-0" }),
    );
    expect(deps.remove.removeLayer).toHaveBeenCalledWith(doc, {
      value: "layer-0",
    });
  });

  it("returns a validation error when validate has neither file nor document", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(input("validate"));
    expect(out.validation?.valid).toBe(false);
    expect(out.validation?.errors).toContain(
      "validate requires a file or a document",
    );
  });

  it("dispatches parse to the validate protocol and returns the document", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(
      input("parse", { file: new File([], "a.psd") }),
    );
    expect(deps.validate.parsePsdFile).toHaveBeenCalled();
    expect(out.operation).toBe("parse");
    expect(out.document).toBeDefined();
  });

  it("maps a thrown validation error to valid:false instead of rejecting", async () => {
    const deps = makeDeps({
      validate: {
        validatePsdFile: vi
          .fn()
          .mockRejectedValue(
            new PsdValidationError(
              { value: "bad magic" },
              { value: "INVALID_FORMAT" },
            ),
          ),
      },
    });
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(
      input("validate", { file: new File([], "a.psd") }),
    );
    expect(out.validation?.valid).toBe(false);
    expect(out.validation?.errors.join("; ")).toContain("INVALID_FORMAT");
  });

  it("returns ok:false with a reason when toggle_visibility omits visible", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    const out = await orchestrator.execute(
      input("toggle_visibility", { document: doc, layerId: "layer-0" }),
    );
    expect(out.editResult?.ok).toBe(false);
    expect(out.editResult?.errors?.join("; ")).toContain("visible");
    expect(deps.visibility.toggleVisibility).not.toHaveBeenCalled();
  });

  it("reports ok:false when a remove targets an unknown layer", async () => {
    const deps = makeDeps({
      remove: {
        removeLayer: vi.fn().mockImplementation((document) => document),
      },
    });
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    const out = await orchestrator.execute(
      input("remove_layer", { document: doc, layerId: "missing" }),
    );
    expect(out.editResult?.ok).toBe(false);
  });

  it("reports ok:true when a remove changes the document", async () => {
    const doc = { layers: [{ id: "layer-0" }], layerCount: 1 } as never;
    const changed = { layers: [], layerCount: 0 } as never;
    const deps = makeDeps({
      remove: { removeLayer: vi.fn().mockReturnValue(changed) },
    });
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(
      input("remove_layer", { document: doc, layerId: "layer-0" }),
    );
    expect(out.editResult?.ok).toBe(true);
  });
});
