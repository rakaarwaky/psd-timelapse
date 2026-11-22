/**
 * Unit tests for PsdOrchestrator: single dispatch over operation.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { PsdOrchestrator } from "../src/agent_psd_orchestrator.js";
import type { IPsdValidateProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { IPsdLayerRearrangeProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { IPsdLayerVisibilityProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { IPsdLayerRemoveProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import type { PsdExecuteInput } from "../../shared/src/psd/taxonomy_psd_vo.js";

function makeDeps(overrides: {
  validate?: Partial<IPsdValidateProtocol>;
  rearrange?: Partial<IPsdLayerRearrangeProtocol>;
  visibility?: Partial<IPsdLayerVisibilityProtocol>;
  remove?: Partial<IPsdLayerRemoveProtocol>;
} = {}) {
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

function input(operation: PsdExecuteInput["operation"], rest: Partial<PsdExecuteInput> = {}): PsdExecuteInput {
  return { operation, ...rest } as PsdExecuteInput;
}

describe("PsdOrchestrator", () => {
  it("dispatches validate to the validate protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(input("validate", { file: new File([], "a.psd") }));
    expect(deps.validate.validatePsdFile).toHaveBeenCalled();
    expect(out.operation).toBe("validate");
  });

  it("dispatches rearrange_layers to the rearrange protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    await orchestrator.execute(input("rearrange_layers", { document: doc, fromIndex: 0, toIndex: 1 }));
    expect(deps.rearrange.rearrangeLayers).toHaveBeenCalledWith(doc, { value: 0 }, { value: 1 });
  });

  it("dispatches toggle_visibility to the visibility protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    await orchestrator.execute(input("toggle_visibility", { document: doc, layerId: "layer-0", visible: false }));
    expect(deps.visibility.toggleVisibility).toHaveBeenCalledWith(doc, { value: "layer-0" }, false);
  });

  it("dispatches remove_layer to the remove protocol", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const doc = { layers: [], layerCount: 0 } as never;
    await orchestrator.execute(input("remove_layer", { document: doc, layerId: "layer-0" }));
    expect(deps.remove.removeLayer).toHaveBeenCalledWith(doc, { value: "layer-0" });
  });

  it("returns a validation error when validate has neither file nor document", async () => {
    const deps = makeDeps();
    const orchestrator = new PsdOrchestrator(deps);
    const out = await orchestrator.execute(input("validate"));
    expect(out.validation?.valid).toBe(false);
    expect(out.validation?.errors).toContain("validate requires a file or a document");
  });
});
