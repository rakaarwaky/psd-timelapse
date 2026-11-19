/**
 * Render job lifecycle capability for the PSD Timelapse client.
 *
 * Manages start, progress polling, result retrieval, view querying,
 * output metadata, cancellation, retry, raw output download, and
 * completed-run listing via transport delegation.
 */

import type { IClientRenderProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { StartRenderRequest } from "../../shared/src/client/taxonomy_client_request.js";
import type {
  CancelResponsePayload,
  ListRunsItemResponse,
  OutputMetaResponsePayload,
  ProgressResponsePayload,
  RunHandleResponsePayload,
  RunResultResponsePayload,
  RunViewResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import {
  API_BASE_URL_DEFAULT,
  ROUTE_RENDERS,
  ROUTE_RENDER_CANCEL,
  ROUTE_RENDER_DETAIL,
  ROUTE_RENDER_PROGRESS,
  ROUTE_RENDER_RETRY,
  ROUTE_RENDER_VIEW,
  ROUTE_OUTPUT,
  ROUTE_OUTPUT_META,
} from "../../shared/src/client/taxonomy_client_constant.js";
import type { ClientRoutePathVO, RunIdVO } from "../../shared/src/client/taxonomy_client_vo.js";
import { normalizeErrorEnvelope } from "../../shared/src/client/utility_client_parser.js";
import { buildApiUrl, formatRoute } from "../../shared/src/client/utility_client_url.js";

// ─── Block 1: Module Declaration ───

type RenderDeps = {
  readonly transport: IClientTransportProtocol;
  readonly baseUrl?: string;
};

// ─── Block 2: Module Contract ───

export class ClientRender implements IClientRenderProtocol {
  private readonly transport: IClientTransportProtocol;
  private readonly baseUrl: string;

  constructor(deps: RenderDeps) {
    this.transport = deps.transport;
    this.baseUrl = deps.baseUrl ?? API_BASE_URL_DEFAULT;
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

  async getProgress(runId: RunIdVO, signal?: AbortSignal): Promise<ProgressResponsePayload> {
    return this.transport.get<ProgressResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_PROGRESS, runId.value),
      signal,
    );
  }

  async getResult(runId: RunIdVO, signal?: AbortSignal): Promise<RunResultResponsePayload> {
    return this.transport.get<RunResultResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_DETAIL, runId.value),
      signal,
    );
  }

  async getView(runId: RunIdVO, signal?: AbortSignal): Promise<RunViewResponsePayload> {
    return this.transport.get<RunViewResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_VIEW, runId.value),
      signal,
    );
  }

  async getOutputMeta(runId: RunIdVO, signal?: AbortSignal): Promise<OutputMetaResponsePayload> {
    return this.transport.get<OutputMetaResponsePayload>(
      this.resolveRoute(ROUTE_OUTPUT_META, runId.value),
      signal,
    );
  }

  async cancelRender(runId: RunIdVO, signal?: AbortSignal): Promise<CancelResponsePayload> {
    return this.transport.post<CancelResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_CANCEL, runId.value),
      undefined,
      signal,
    );
  }

  async retryRender(runId: RunIdVO, signal?: AbortSignal): Promise<RunHandleResponsePayload> {
    return this.transport.post<RunHandleResponsePayload>(
      this.resolveRoute(ROUTE_RENDER_RETRY, runId.value),
      undefined,
      signal,
    );
  }

  async getOutput(runId: RunIdVO, signal?: AbortSignal): Promise<Blob> {
    const route = formatRoute(ROUTE_OUTPUT, { run_id: runId.value });
    const url = buildApiUrl(this.baseUrl, route);
    const response = await fetch(url, {
      headers: { Accept: "video/mp4" },
      signal,
    });
    if (!response.ok) {
      let json: unknown;
      try {
        json = await response.json();
      } catch {
        json = null;
      }
      throw normalizeErrorEnvelope(response.status, json);
    }
    return response.blob();
  }

  async listCompletedRuns(signal?: AbortSignal): Promise<readonly ListRunsItemResponse[]> {
    const response = await this.transport.get<{ items: ListRunsItemResponse[] }>(
      ROUTE_RENDERS,
      signal,
    );
    return response.items;
  }

  // ─── Block 3: Module Helpers ───

  private resolveRoute(template: ClientRoutePathVO, runId: string): string {
    return formatRoute(template.value, { run_id: runId });
  }
}
