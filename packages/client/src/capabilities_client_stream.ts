/**
 * Server-Sent Events streaming capability for the PSD Timelapse client.
 *
 * Uses chunked `fetch` with `ReadableStream` reader against
 * `/api/renders/:run_id/events`. Owns its own AbortController — does
 * NOT reuse `IClientTransportProtocol` since SSE needs raw stream access.
 */

import type { IClientStreamProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type {
  ProgressResponsePayload,
  RunResultResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import {
  API_BASE_URL_DEFAULT,
  ROUTE_RENDER_EVENTS,
} from "../../shared/src/client/taxonomy_client_constant.js";
import { ServerStreamError } from "../../shared/src/client/taxonomy_client_error.js";
import type {
  CauseVO,
  RunIdParam,
  StateEvent,
  StreamOptions,
} from "../../shared/src/client/taxonomy_client_vo.js";
import {
  normalizeErrorEnvelope,
  parseJsonSafely,
  parseSseChunk,
} from "../../shared/src/client/utility_client_parser.js";
import {
  buildApiUrl,
  formatRoute,
} from "../../shared/src/client/utility_client_url.js";

function resolveRunId(runId: RunIdParam): string {
  return typeof runId === "string" ? runId : runId.value;
}

// ─── Block 1: Module Declaration ───

// ─── Block 2: Module Contract ───

export class ClientStream implements IClientStreamProtocol {
  private readonly baseUrl: string;

  constructor(options?: StreamOptions) {
    this.baseUrl = options?.baseUrl ?? API_BASE_URL_DEFAULT;
  }

  subscribeEvents(
    runId: RunIdParam,
    onState: (state: StateEvent) => void,
    onProgress: (progress: ProgressResponsePayload) => void,
    onTerminal: (result: RunResultResponsePayload) => void,
    onError: (error: Error) => void,
  ): () => void {
    const controller = new AbortController();
    this.consumeStream(
      resolveRunId(runId),
      controller,
      onState,
      onProgress,
      onTerminal,
      onError,
    );
    return () => controller.abort();
  }

  // ─── Block 3: Module Helpers ───

  private async consumeStream(
    runId: string,
    controller: AbortController,
    onState: (state: StateEvent) => void,
    onProgress: (progress: ProgressResponsePayload) => void,
    onTerminal: (result: RunResultResponsePayload) => void,
    onError: (error: Error) => void,
  ): Promise<void> {
    const route = formatRoute(ROUTE_RENDER_EVENTS, { run_id: runId });
    const url = buildApiUrl(this.baseUrl, route);

    let response: Response;
    try {
      response = await fetch(url, {
        headers: { Accept: "text/event-stream" },
        signal: controller.signal,
      });
    } catch (err: unknown) {
      if (controller.signal.aborted) return;
      const cause: CauseVO | undefined =
        err instanceof Error ? { value: err } : undefined;
      onError(
        new ServerStreamError(
          {
            value:
              err instanceof Error ? err.message : "Stream connection failed",
          },
          cause,
        ),
      );
      return;
    }

    if (!response.ok) {
      let json: unknown;
      try {
        json = await response.json();
      } catch {
        json = null;
      }
      onError(normalizeErrorEnvelope(response.status, json));
      return;
    }

    const body = response.body;
    if (!body) {
      onError(new ServerStreamError({ value: "Response body is null" }));
      return;
    }

    const reader = body.getReader();
    const decoder = new TextDecoder();
    let receivedTerminal = false;

    try {
      let buffer = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const frames = parseSseChunk(buffer);

        for (const frame of frames) {
          this.dispatchFrame(frame, onState, onProgress, onTerminal);
          if (frame.event === "terminal") {
            receivedTerminal = true;
            reader.cancel().catch(() => {});
            return;
          }
        }

        const lastBoundary = buffer.match(/\r?\n\r?\n(?![\s\S]*\r?\n\r?\n)/);
        if (lastBoundary?.index !== undefined) {
          buffer = buffer.slice(lastBoundary.index + lastBoundary[0].length);
        }
      }
    } catch (err: unknown) {
      if (controller.signal.aborted) return;
      const cause: CauseVO | undefined =
        err instanceof Error ? { value: err } : undefined;
      onError(
        new ServerStreamError(
          { value: err instanceof Error ? err.message : "Stream read failed" },
          cause,
        ),
      );
      return;
    }

    if (!receivedTerminal && !controller.signal.aborted) {
      onError(
        new ServerStreamError({
          value: "Stream closed without terminal event",
        }),
      );
    }
  }

  private dispatchFrame(
    frame: { event?: string; data: string },
    onState: (state: StateEvent) => void,
    onProgress: (progress: ProgressResponsePayload) => void,
    onTerminal: (result: RunResultResponsePayload) => void,
  ): void {
    const parsed = parseJsonSafely(frame.data);
    if (parsed === null) return;

    switch (frame.event) {
      case "state": {
        if (typeof parsed !== "object" || parsed === null) return;
        const state = parsed as Record<string, unknown>;
        if (
          typeof state.stage !== "string" ||
          typeof state.run_id !== "string" ||
          typeof state.terminal !== "boolean"
        ) {
          return;
        }
        onState({
          stage: { value: state.stage },
          runId: { value: state.run_id },
          terminal: { value: state.terminal },
        });
        break;
      }
      case "progress":
        onProgress(parsed as ProgressResponsePayload);
        break;
      case "terminal":
        onTerminal(parsed as RunResultResponsePayload);
        break;
    }
  }
}
