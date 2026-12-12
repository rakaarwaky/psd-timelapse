/**
 * Agent orchestrator for the PSD Timelapse psd feature.
 *
 * Composes all subsystem protocol implementations into a single
 * `IPsdAggregate` facade. Orchestration-only — no direct I/O,
 * no business calculations; every operation delegates to an
 * injected protocol and maps request shapes to `PsdExecuteOutput`.
 *
 * `execute(...)` is the single dispatch entry point. It switches on
 * `PsdExecuteInput.operation` and routes to the matching subsystem
 * protocol. Validation failures thrown by the validate capability are
 * caught here and mapped to a `PsdValidationVO` so `execute` never
 * rejects for a validation failure.
 *
 * AES405 agent role — implements `IPsdAggregate`; depends on contract
 * (aggregate mandatory) + contract(protocol); ≥2 injected protocol
 * subsystems (validate + layer-edit); no business calculation, no I/O,
 * stateless, no module-level free functions, max 3 type declarations,
 * no `any`.
 */

import type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";
import type {
  IPsdValidateProtocol,
  IPsdLayerRearrangeProtocol,
  IPsdLayerVisibilityProtocol,
  IPsdLayerRemoveProtocol,
} from "../../shared/src/psd/contract_psd_protocol.js";
import type {
  PsdExecuteInput,
  PsdExecuteOutput,
  PsdValidationVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import { PsdValidationError } from "../../shared/src/psd/taxonomy_psd_error.js";

// ─── Block 1: Module Declaration ───

export type PsdOrchestratorDeps = {
  readonly validate: IPsdValidateProtocol;
  readonly rearrange: IPsdLayerRearrangeProtocol;
  readonly visibility: IPsdLayerVisibilityProtocol;
  readonly remove: IPsdLayerRemoveProtocol;
};

// ─── Block 2: Module Contract ───

export class PsdOrchestrator implements IPsdAggregate {
  private readonly validateCapability: IPsdValidateProtocol;
  private readonly rearrangeCapability: IPsdLayerRearrangeProtocol;
  private readonly visibilityCapability: IPsdLayerVisibilityProtocol;
  private readonly removeCapability: IPsdLayerRemoveProtocol;

  constructor(deps: PsdOrchestratorDeps) {
    this.validateCapability = deps.validate;
    this.rearrangeCapability = deps.rearrange;
    this.visibilityCapability = deps.visibility;
    this.removeCapability = deps.remove;
  }

  async execute(input: PsdExecuteInput): Promise<PsdExecuteOutput> {
    switch (input.operation) {
      case "validate":
        return this.doValidate(input);
      case "parse":
        return this.doParse(input);
      case "rearrange_layers":
        return this.doRearrange(input);
      case "toggle_visibility":
        return this.doToggleVisibility(input);
      case "remove_layer":
        return this.doRemoveLayer(input);
      default:
        return this.doUnreachable(input.operation);
    }
  }

  // ─── Dispatch cases ───

  private async doValidate(input: PsdExecuteInput): Promise<PsdExecuteOutput> {
    let validation: PsdValidationVO;
    if (input.file !== undefined) {
      validation = await this.runValidate(() =>
        this.validateCapability.validatePsdFile(input.file!),
      );
    } else if (input.document !== undefined) {
      validation = this.validateCapability.validatePsdDocument(input.document);
    } else {
      validation = {
        valid: false,
        errors: ["validate requires a file or a document"],
        summary: {},
        layerCount: 0,
      };
    }
    return { operation: "validate", validation };
  }

  private async doParse(input: PsdExecuteInput): Promise<PsdExecuteOutput> {
    if (input.file === undefined) {
      return {
        operation: "parse",
        editResult: {
          ok: false,
          layerCount: 0,
          errors: ["parse requires a file"],
        },
      };
    }
    try {
      const document = await this.validateCapability.parsePsdFile(input.file);
      return { operation: "parse", document };
    } catch (err) {
      return {
        operation: "parse",
        editResult: {
          ok: false,
          layerCount: 0,
          errors: [this.errorMessage(err)],
        },
      };
    }
  }

  private async doRearrange(input: PsdExecuteInput): Promise<PsdExecuteOutput> {
    if (
      input.document === undefined ||
      input.fromIndex === undefined ||
      input.toIndex === undefined
    ) {
      return {
        operation: "rearrange_layers",
        editResult: {
          ok: false,
          layerCount: 0,
          errors: [
            "rearrange_layers requires a document, fromIndex, and toIndex",
          ],
        },
      };
    }
    const document = this.rearrangeCapability.rearrangeLayers(
      input.document,
      { value: input.fromIndex },
      { value: input.toIndex },
    );
    return {
      operation: "rearrange_layers",
      document,
      editResult: {
        ok: true,
        editedLayerId: undefined,
        layerCount: document.layerCount,
      },
    };
  }

  private async doToggleVisibility(
    input: PsdExecuteInput,
  ): Promise<PsdExecuteOutput> {
    if (
      input.document === undefined ||
      input.layerId === undefined ||
      input.visible === undefined
    ) {
      return {
        operation: "toggle_visibility",
        editResult: {
          ok: false,
          layerCount: 0,
          errors: [
            "toggle_visibility requires a document, layerId, and visible",
          ],
        },
      };
    }
    const document = this.visibilityCapability.toggleVisibility(
      input.document,
      { value: input.layerId },
      input.visible,
    );
    return {
      operation: "toggle_visibility",
      document,
      editResult: {
        ok: document !== input.document,
        editedLayerId: input.layerId,
        layerCount: document.layerCount,
      },
    };
  }

  private async doRemoveLayer(
    input: PsdExecuteInput,
  ): Promise<PsdExecuteOutput> {
    if (input.document === undefined || input.layerId === undefined) {
      return {
        operation: "remove_layer",
        editResult: {
          ok: false,
          layerCount: 0,
          errors: ["remove_layer requires a document and layerId"],
        },
      };
    }
    const document = this.removeCapability.removeLayer(input.document, {
      value: input.layerId,
    });
    return {
      operation: "remove_layer",
      document,
      editResult: {
        ok: document !== input.document,
        editedLayerId: input.layerId,
        layerCount: document.layerCount,
      },
    };
  }

  // ─── Inherent helpers ───

  private async runValidate(
    run: () => Promise<PsdValidationVO>,
  ): Promise<PsdValidationVO> {
    try {
      return await run();
    } catch (err) {
      return {
        valid: false,
        errors: [this.errorMessage(err)],
        summary: {},
        layerCount: 0,
      };
    }
  }

  private errorMessage(err: unknown): string {
    if (err instanceof PsdValidationError) {
      return `${err.code.value}: ${err.message}`;
    }
    return err instanceof Error ? err.message : String(err);
  }

  private doUnreachable(_operation: never): PsdExecuteOutput {
    return { operation: _operation };
  }
}
