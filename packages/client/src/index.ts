/**
 * Public API barrel for the PSD Timelapse client transport layer.
 *
 * Surfaces import from this single entry point. Capability classes,
 * orchestrator, contracts, taxonomies, and errors are all re-exported.
 */

export { createClientAggregate } from "./root_client_container.js";
export type { ClientContainerConfig } from "./root_client_container.js";
export { ClientOrchestrator } from "./agent_client_orchestrator.js";
export type { ClientOrchestratorDeps } from "./agent_client_orchestrator.js";

// ── Shared contracts ─────────────────────────────────────
export type {
  IClientAggregate,
  RenderExecutionHandle,
} from "../../shared/src/client/contract_client_aggregate.js";
export type {
  IClientTransportProtocol,
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
} from "../../shared/src/client/contract_client_protocol.js";

// ── Shared taxonomies ───────────────────────────────────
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
} from "../../shared/src/client/taxonomy_client_vo.js";
export type {
  InspectInputRequest,
  StartRenderRequest,
} from "../../shared/src/client/taxonomy_client_request.js";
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
} from "../../shared/src/client/taxonomy_client_response.js";

// ── Shared errors ───────────────────────────────────────
export {
  ClientError,
  ApiTransportError,
  NetworkConnectionError,
  ServerStreamError,
} from "../../shared/src/client/taxonomy_client_error.js";

// ── Shared constants ────────────────────────────────────
export {
  API_BASE_URL_DEFAULT,
  ROUTE_HEALTH,
  ROUTE_CONFIG,
  ROUTE_INSPECT,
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
} from "../../shared/src/client/taxonomy_client_constant.js";

// ── Shared utilities ────────────────────────────────────
export {
  parseSseChunk,
  parseJsonSafely,
  normalizeErrorEnvelope,
} from "../../shared/src/client/utility_client_parser.js";
export {
  formatRoute,
  buildApiUrl,
  appendQueryParams,
} from "../../shared/src/client/utility_client_url.js";