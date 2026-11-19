/**
 * Public API barrel for the PSD Timelapse client transport layer.
 *
 * Surfaces import from this single entry point. Capability classes,
 * orchestrator, contracts, taxonomies, and errors are all re-exported.
 */

// ── Composition root ─────────────────────────────────────
export { createClientAggregate } from "./root_client_container.js";
export type { ClientContainerConfig } from "./root_client_container.js";

// ── Agent (orchestrator) ─────────────────────────────────
export { ClientOrchestrator } from "./agent_client_orchestrator.js";
export type { ClientOrchestratorDeps } from "./agent_client_orchestrator.js";

// ── Capabilities ─────────────────────────────────────────
export { ClientTransport } from "./capabilities_client_transport.js";
export { ClientInspect } from "./capabilities_client_inspect.js";
export { ClientRender } from "./capabilities_client_render.js";
export { ClientStream } from "./capabilities_client_stream.js";
export { ClientSystem } from "./capabilities_client_system.js";

// ── Shared taxonomy via barrel ───────────────────────────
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
} from "../../shared/src/client/index.js";
export {
  ClientError,
  ApiTransportError,
  NetworkConnectionError,
  ServerStreamError,
} from "../../shared/src/client/index.js";

// ── Shared contracts ─────────────────────────────────────
export type {
  IClientAggregate,
  RenderExecutionHandle,
} from "../../shared/src/client/index.js";
export type {
  IClientTransportProtocol,
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
} from "../../shared/src/client/index.js";
