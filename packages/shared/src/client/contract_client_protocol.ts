/**
 * Subsystem protocol contracts for the PSD Timelapse client transport.
 *
 * Each protocol defines one vertical slice that a capabilities layer
 * must implement. `IClientTransportProtocol` owns the raw HTTP round-trip;
 * the domain protocols compose it into named operations.
 */

import type {
  InspectInputRequest,
  StartRenderRequest,
} from "./taxonomy_client_request.js";
import type {
  CancelResponsePayload,
  ConfigResponsePayload,
  HealthResponsePayload,
  InspectResponsePayload,
  ListRunsItemResponse,
  OutputMetaResponsePayload,
  ProgressResponsePayload,
  RunHandleResponsePayload,
  RunResultResponsePayload,
  RunViewResponsePayload,
} from "./taxonomy_client_response.js";

/** Low-level HTTP transport protocol. */
export interface IClientTransportProtocol {
  get<T>(path: string, signal?: AbortSignal): Promise<T>;
  post<T, B = unknown>(path: string, body?: B, signal?: AbortSignal): Promise<T>;
}

/** PSD inspection capability protocol. */
export interface IClientInspectProtocol {
  inspectPsd(request: InspectInputRequest, signal?: AbortSignal): Promise<InspectResponsePayload>;
}

/** Render lifecycle capability protocol. */
export interface IClientRenderProtocol {
  startRender(request: StartRenderRequest, signal?: AbortSignal): Promise<RunHandleResponsePayload>;
  getProgress(runId: string, signal?: AbortSignal): Promise<ProgressResponsePayload>;
  getResult(runId: string, signal?: AbortSignal): Promise<RunResultResponsePayload>;
  getView(runId: string, signal?: AbortSignal): Promise<RunViewResponsePayload>;
  getOutputMeta(runId: string, signal?: AbortSignal): Promise<OutputMetaResponsePayload>;
  cancelRender(runId: string, signal?: AbortSignal): Promise<CancelResponsePayload>;
  retryRender(runId: string, signal?: AbortSignal): Promise<RunHandleResponsePayload>;
  getOutput(runId: string, signal?: AbortSignal): Promise<Blob>;
  listCompletedRuns(signal?: AbortSignal): Promise<readonly ListRunsItemResponse[]>;
}

/** Server-Sent Events stream capability protocol. */
export interface IClientStreamProtocol {
  subscribeEvents(
    runId: string,
    onState: (state: { stage: string; run_id: string; terminal: boolean }) => void,
    onProgress: (progress: ProgressResponsePayload) => void,
    onTerminal: (result: RunResultResponsePayload) => void,
    onError: (error: Error) => void,
  ): () => void;
}

/** System diagnostic and configuration protocol. */
export interface IClientSystemProtocol {
  getHealth(signal?: AbortSignal): Promise<HealthResponsePayload>;
  getConfig(signal?: AbortSignal): Promise<ConfigResponsePayload>;
}
