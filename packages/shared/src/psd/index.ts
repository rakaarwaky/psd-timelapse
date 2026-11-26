/**
 * Public barrel for the PSD Timelapse psd shared mirror.
 *
 * Re-exports all taxonomy value objects, errors, requests, responses,
 * constants, utilities, and contracts so consumers import from a
 * single entry point.
 *
 * Mirrors packages/shared/src/client/index.ts exactly.
 */

// ── Taxonomy value objects ───────────────────────────────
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
  LayerIdVO,
  LayerIndexVO,
  ParsedLayerVO,
  PsdErrorCodeVO,
  PsdErrorMessageVO,
  PsdErrorRetryableVO,
  PsdErrorStatusVO,
  PsdSecurityAuditEventVO,
} from "./taxonomy_psd_vo.js";

// ── Taxonomy errors ──────────────────────────────────────
export {
  PsdError,
  PsdParseError,
  PsdValidationError,
} from "./taxonomy_psd_error.js";

// ── Taxonomy requests ────────────────────────────────────
export type {
  ValidatePsdRequest,
  RearrangeLayersRequest,
  ToggleVisibilityRequest,
  RemoveLayerRequest,
} from "./taxonomy_psd_request.js";

// ── Taxonomy responses ───────────────────────────────────
export type {
  ValidatePsdResponsePayload,
  LayerEditResponsePayload,
} from "./taxonomy_psd_response.js";

// ── Taxonomy constants ───────────────────────────────────
export {
  PSD_MAGIC_BYTES,
  MAX_PSD_FILE_SIZE_BYTES,
  MAX_LAYER_COUNT,
  PsdConstantKind,
} from "./taxonomy_psd_constant.js";

// ── Taxonomy utilities ───────────────────────────────────
export {
  parsePsdFile,
  parsePsdLayers,
  serializePsdDocument,
  validateMagicBytes,
  validateFileHeader,
  hasPsdExtension,
  readFileBytes,
  validatePsdDocument,
  readLayerInfoSection,
  parsePsdLayerCount,
  readPsdWidth,
  readPsdHeight,
  PSD_HEADER_SIZE,
  HEADER_HEIGHT_OFFSET,
  HEADER_WIDTH_OFFSET,
  COLOR_MODE_DATA_LENGTH_OFFSET,
  LAYER_INFO_LENGTH_FIELD_SIZE,
  LAYER_RECORD_FIXED_FIELDS_BEFORE_CHANNELS,
  LAYER_CHANNEL_INFO_BYTES,
  LAYER_RECORD_FIXED_FIELDS_AFTER_CHANNELS,
  MIN_HEADER_BYTES,
} from "./utility_psd_parser.js";

// ── Taxonomy contracts ───────────────────────────────────
export type {
  IPsdAggregate,
} from "./contract_psd_aggregate.js";
export type {
  IPsdValidateProtocol,
  IPsdLayerRearrangeProtocol,
  IPsdLayerVisibilityProtocol,
  IPsdLayerRemoveProtocol,
} from "./contract_psd_protocol.js";
