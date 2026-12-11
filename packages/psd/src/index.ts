/**
 * Public API barrel for the PSD Timelapse psd feature package.
 *
 * Surfaces import from this single entry point. Only the composition
 * root (`createPsdAggregate`) and shared contracts/types are exported;
 * concrete capability classes and the orchestrator stay hidden behind
 * the `IPsdAggregate` facade (AES402 aggregate encapsulation).
 */

// ── Composition root ─────────────────────────────────────
export { createPsdAggregate } from "./root_psd_container.js";

// ── Shared taxonomy via barrel ───────────────────────────
export type {
  PsdDocumentVO,
  LayerVO,
  LayerBoundsVO,
  PsdFileInfoVO,
  PsdEditOperationVO,
  PsdExecuteInput,
  PsdExecuteOutput,
  PsdValidationVO,
  PsdEditResultVO,
  ParsedLayerVO,
  PsdSecurityAuditEventVO,
} from "../../shared/src/psd/index.js";

export {
  PsdError,
  PsdParseError,
  PsdValidationError,
} from "../../shared/src/psd/index.js";

export type {
  ValidatePsdRequest,
  RearrangeLayersRequest,
  ToggleVisibilityRequest,
  RemoveLayerRequest,
} from "../../shared/src/psd/index.js";

export type {
  ValidatePsdResponsePayload,
  LayerEditResponsePayload,
} from "../../shared/src/psd/index.js";

export {
  PSD_MAGIC_BYTES,
  MAX_PSD_FILE_SIZE_BYTES,
  MAX_LAYER_COUNT,
  PsdConstantKind,
} from "../../shared/src/psd/index.js";

export {
  parsePsdFile,
  parsePsdLayers,
  serializePsdDocument,
  validateMagicBytes,
  validateFileHeader,
  hasPsdExtension,
} from "../../shared/src/psd/index.js";

// ── Shared contracts ─────────────────────────────────────
export type { IPsdAggregate } from "../../shared/src/psd/index.js";
export type {
  IPsdValidateProtocol,
  IPsdLayerRearrangeProtocol,
  IPsdLayerVisibilityProtocol,
  IPsdLayerRemoveProtocol,
} from "../../shared/src/psd/index.js";
