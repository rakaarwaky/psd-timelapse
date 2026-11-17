/**
 * Subsystem protocol contracts for the PSD Timelapse client transport.
 *
 * Each protocol defines one vertical slice that a capabilities layer
 * must implement. `IClientTransportProtocol` owns the raw HTTP round-trip;
 * the domain protocols compose it into named operations.
 */

import type { InspectInputRequest, StartRenderRequest } from "./taxonomy_client_request.js";
import type {
  HealthResponsePayload,
  ConfigResponsePayload,
  InspectResponsePayload,
  RunHandleResponsePayload,
  ProgressResponsePayload,
  RunResultResponsePayload,
  CancelResponsePayload,
  RunViewResponsePayload,
  OutputMetaResponsePayload,
} from "./taxonomy_client_response.js";
import type { ProgressSnapshotVO } from "./taxonomy_client_vo.js";

// ── Raw transport ────────────────────────────────────────
export interface IClientTransportProtocol {
  get<T>(route: string): Promise<T>;
  post<T>(route: string, body?: unknown): Promise<T>;
}

// ── Inspect ──────────────────────────────────────────────
export interface IClientInspectProtocol {
  inspect(request: InspectInputRequest): Promise<InspectResponsePayload>;
}

// ── Render lifecycle ─────────────────────────────────────
export interface IClientRenderProtocol {
  startRender(request: StartRenderRequest): Promise<RunHandleResponsePayload>;
  checkProgress(runId: string): Promise<ProgressResponsePayload>;
  fetchResult(runId: string): Promise<RunResultResponsePayload>;
  cancel(runId: string): Promise<CancelResponsePayload>;
  retry(runId: string): Promise<RunHandleResponsePayload>;
  getView(runId: string): Promise<RunViewResponsePayload>;
  getOutputMeta(runId: string): Promise<OutputMetaResponsePayload>;
}

// ── SSE stream ───────────────────────────────────────────
export interface IClientStreamProtocol {
  watchProgress(
    runId: string,
    onProgress: (snapshot: ProgressSnapshotVO) => void,
    onTerminal: (result: RunResultResponsePayload) => void,
  ): { close(): void };
}

// ── System ───────────────────────────────────────────────
export interface IClientSystemProtocol {
  probeHealth(): Promise<HealthResponsePayload>;
  loadConfig(): Promise<ConfigResponsePayload>;
}
