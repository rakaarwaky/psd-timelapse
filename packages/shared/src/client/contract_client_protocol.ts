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
  UploadFileResponsePayload,
} from "./taxonomy_client_response.js";
import type {
  BooleanVO,
  ClientRoutePathVO,
  RunIdVO,
  StageVO,
} from "./taxonomy_client_vo.js";

/** Low-level HTTP transport protocol. */
export interface IClientTransportProtocol {
  get<T>(path: ClientRoutePathVO, signal?: AbortSignal): Promise<T>;
  post<T, B = unknown>(
    path: ClientRoutePathVO,
    body?: B,
    signal?: AbortSignal,
  ): Promise<T>;
}

/** PSD inspection capability protocol. */
export interface IClientInspectProtocol {
  inspectPsd(
    request: InspectInputRequest,
    signal?: AbortSignal,
  ): Promise<InspectResponsePayload>;
}

/** Render lifecycle capability protocol. */
export interface IClientRenderProtocol {
  startRender(
    request: StartRenderRequest,
    signal?: AbortSignal,
  ): Promise<RunHandleResponsePayload>;
  getProgress(
    runId: RunIdVO,
    signal?: AbortSignal,
  ): Promise<ProgressResponsePayload>;
  getResult(
    runId: RunIdVO,
    signal?: AbortSignal,
  ): Promise<RunResultResponsePayload>;
  getView(
    runId: RunIdVO,
    signal?: AbortSignal,
  ): Promise<RunViewResponsePayload>;
  getOutputMeta(
    runId: RunIdVO,
    signal?: AbortSignal,
  ): Promise<OutputMetaResponsePayload>;
  cancelRender(
    runId: RunIdVO,
    signal?: AbortSignal,
  ): Promise<CancelResponsePayload>;
  retryRender(
    runId: RunIdVO,
    signal?: AbortSignal,
  ): Promise<RunHandleResponsePayload>;
  getOutput(runId: RunIdVO, signal?: AbortSignal): Promise<Blob>;
  listCompletedRuns(
    signal?: AbortSignal,
  ): Promise<readonly ListRunsItemResponse[]>;
}

/** Server-Sent Events stream capability protocol. */
export interface IClientStreamProtocol {
  subscribeEvents(
    runId: RunIdVO,
    onState: (state: {
      stage: StageVO;
      runId: RunIdVO;
      terminal: BooleanVO;
    }) => void,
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

/** PSD upload capability protocol. */
export interface IClientUploadProtocol {
  uploadFile(
    file: File,
    signal?: AbortSignal,
  ): Promise<UploadFileResponsePayload>;
}
