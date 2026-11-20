/**
 * Public barrel for the PSD Timelapse client transport layer shared taxonomy.
 *
 * Re-exports all taxonomy value objects, errors, requests, responses, constants,
 * and utilities so consumers import from a single entry point.
 */

// ── Taxonomy value objects ───────────────────────────────
export type {
  PipelineStageVO,
  RunIdVO,
  LayerClassificationType,
  LayerBoundsVO,
  LayerMetadataVO,
  PsdDocumentInfoVO,
  ProgressSnapshotVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
  InspectFullVO,
  RenderDownloadVO,
  RenderCompletedVO,
  ClientUploadPathVO,
  ErrorCodeVO,
  MessageVO,
  BooleanVO,
  StatusCodeVO,
  StageVO,
  CauseVO,
  ClientInputPathVO,
  ClientOutputPathVO,
  ClientOperationVO,
  ClientExecuteInput,
  ClientExecuteOutput,
} from "./taxonomy_client_vo.js";

// ── Taxonomy errors ──────────────────────────────────────
export {
  ClientError,
  ApiTransportError,
  NetworkConnectionError,
  ServerStreamError,
} from "./taxonomy_client_error.js";

// ── Taxonomy requests ────────────────────────────────────
export type {
  InspectInputRequest,
  StartRenderRequest,
} from "./taxonomy_client_request.js";

// ── Taxonomy responses ───────────────────────────────────
export type {
  HealthResponsePayload,
  ConfigResponsePayload,
  InspectResponsePayload,
  LayerPayload,
  RunHandleResponsePayload,
  ProgressResponsePayload,
  RunErrorDetailPayload,
  RunResultResponsePayload,
  CancelResponsePayload,
  RunViewResponsePayload,
  OutputMetaResponsePayload,
  ListRunsItemResponse,
  ApiErrorEnvelopePayload,
  UploadFileResponsePayload,
} from "./taxonomy_client_response.js";

// ── Taxonomy constants ───────────────────────────────────
export {
  API_BASE_URL_DEFAULT,
  ROUTE_HEALTH,
  ROUTE_CONFIG,
  ROUTE_INSPECT,
  ROUTE_UPLOAD,
  ROUTE_RENDERS,
  ROUTE_RENDER_DETAIL,
  ROUTE_RENDER_PROGRESS,
  ROUTE_RENDER_CANCEL,
  ROUTE_RENDER_RETRY,
  ROUTE_RENDER_EVENTS,
  ROUTE_RENDER_VIEW,
  ROUTE_OUTPUT,
  ROUTE_OUTPUT_META,
  POLL_INTERVAL_DEFAULT_MS,
  TIMEOUT_DEFAULT_MS,
  SSE_RECONNECT_INTERVAL_MS,
} from "./taxonomy_client_constant.js";

// ── Taxonomy utilities ───────────────────────────────────
export {
  parseSseChunk,
  parseJsonSafely,
  normalizeErrorEnvelope,
} from "./utility_client_parser.js";
export {
  formatRoute,
  buildApiUrl,
  appendQueryParams,
} from "./utility_client_url.js";

// ── Taxonomy contracts ───────────────────────────────────
export type {
  IClientAggregate,
  RenderExecutionHandle,
} from "./contract_client_aggregate.js";
export type {
  IClientTransportProtocol,
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
  IClientUploadProtocol,
} from "./contract_client_protocol.js";
