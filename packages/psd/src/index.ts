/**
 * Public API barrel for the PSD Timelapse psd feature package.
 *
 * Surfaces import from this single entry point. Capability classes,
 * orchestrator, container, contracts, taxonomies, and errors are all
 * re-exported. Mirrors packages/client/src/index.ts exactly.
 */

// ── Composition root ─────────────────────────────────────
export { createPsdAggregate } from "./root_psd_container.js";
export type { PsdContainerConfig } from "./root_psd_container.js";

// ── Agent (orchestrator) ─────────────────────────────────
export { PsdOrchestrator } from "./agent_psd_orchestrator.js";
export type { PsdOrchestratorDeps } from "./agent_psd_orchestrator.js";

// ── Capabilities ─────────────────────────────────────────
export { PsdValidate } from "./capabilities_psd_validate.js";
export { PsdLayerRearrange } from "./capabilities_psd_layer_rearrange.js";
export { PsdLayerVisibility } from "./capabilities_psd_layer_visibility.js";
export { PsdLayerRemove } from "./capabilities_psd_layer_remove.js";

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
} from "../../shared/src/psd/taxonomy_psd_vo.js";

export {
  PsdError,
  PsdParseError,
  PsdValidationError,
} from "../../shared/src/psd/taxonomy_psd_error.js";

export type {
  ValidatePsdRequest,
  RearrangeLayersRequest,
  ToggleVisibilityRequest,
  RemoveLayerRequest,
} from "../../shared/src/psd/taxonomy_psd_request.js";

export type {
  ValidatePsdResponsePayload,
  LayerEditResponsePayload,
} from "../../shared/src/psd/taxonomy_psd_response.js";

export {
  PSD_MAGIC_BYTES,
  MAX_PSD_FILE_SIZE_BYTES,
  MAX_LAYER_COUNT,
  PsdConstantKind,
} from "../../shared/src/psd/taxonomy_psd_constant.js";

export {
  parsePsdFile,
  serializePsdDocument,
  validateMagicBytes,
  validateFileHeader,
  hasPsdExtension,
  type ParsedLayerVO,
} from "../../shared/src/psd/utility_psd_parser.js";

// ── Shared contracts ─────────────────────────────────────
export type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";
export type {
  IPsdValidateProtocol,
  IPsdLayerRearrangeProtocol,
  IPsdLayerVisibilityProtocol,
  IPsdLayerRemoveProtocol,
} from "../../shared/src/psd/contract_psd_protocol.js";
