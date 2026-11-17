/**
 * Render job lifecycle capability for the PSD Timelapse client.
 *
 * Manages start, progress polling, result retrieval, view querying,
 * output metadata, cancellation, and retry via transport delegation.
 */

import type { IClientRenderProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { StartRenderRequest } from "../../shared/src/client/taxonomy_client_request.js";
import type {
  CancelResponsePayload,
  OutputMetaResponsePayload,
  ProgressResponsePayload,
  RunHandleResponsePayload,
  RunResultResponsePayload,
  RunViewResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import {
  ROUTE_RENDERS,
  ROUTE_RENDER_CANCEL,
  ROUTE_RENDER_DETAIL,
  ROUTE_RENDER_PROGRESS,
  ROUTE_RENDER_RETRY,
  ROUTE_RENDER_VIEW,
  ROUTE_OUTPUT_META,
} from "../../shared/src/client/taxonomy_client_constant.js";
import { formatRoute } from "../../shared/src/client/utility_client_url.js";

// ── Type Definitions ─────────────────────────────────────

type RenderDeps = {
  readonly transport: IClientTransportProtocol;
};

// ── Protocol Implementation ──────────────────────────────

export class ClientRender implements IClientRenderProtocol {
  private readonly transport: IClientTransportProtocol;

  constructor(deps: RenderDeps) {
    this.transport = deps.transport;
  }

  async startRender(
    request: StartRenderRequest,
    signal?: AbortSignal,
  ): Promise<RunHandleResponsePayload> {
    return this.transport.post<RunHandleResponsePayload, StartRenderRequest>(
      ROUTE_RENDERS,
      request,
      signal,
    );
  }

  async getProgress(runId: string, signal?: AbortSignal): Promise<ProgressResponsePayload> {
    return this.transport.get<ProgressResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_PROGRESS, runId),
      signal,
    );
  }

  async getResult(runId: string, signal?: AbortSignal): Promise<RunResultResponsePayload> {
    return this.transport.get<RunResultResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_DETAIL, runId),
      signal,
    );
  }

  async getView(runId: string, signal?: AbortSignal): Promise<RunViewResponsePayload> {
    return this.transport.get<RunViewResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_VIEW, runId),
      signal,
    );
  }

  async getOutputMeta(runId: string, signal?: AbortSignal): Promise<OutputMetaResponsePayload> {
    return this.transport.get<OutputMetaResponsePayload>(
      this.resolveRoute(ROUTE_OUTPUT_META, runId),
      signal,
    );
  }

  async cancelRender(runId: string, signal?: AbortSignal): Promise<CancelResponsePayload> {
    return this.transport.post<CancelResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_CANCEL, runId),
      undefined,
      signal,
    );
  }

  async retryRender(runId: string, signal?: AbortSignal): Promise<RunHandleResponsePayload> {
    return this.transport.post<RunHandleResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_RETRY, runId),
      undefined,
      signal,
    );
  }

  // ── Inherent Implementation & Internal Helpers ───────────

  private resolveRoute(template: string, runId: string): string {
    return formatRoute(template, { run_id: runId });
  }
}
