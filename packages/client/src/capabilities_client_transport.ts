/**
 * HTTP transport capability for the PSD Timelapse client.
 *
 * Wraps global `fetch` with base URL, default headers, abort signal
 * composition, JSON decoding, and error envelope normalization.
 */

import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import {
  API_BASE_URL_DEFAULT,
  TIMEOUT_DEFAULT_MS,
} from "../../shared/src/client/taxonomy_client_constant.js";
import { NetworkConnectionError } from "../../shared/src/client/taxonomy_client_error.js";
import type {
  CauseVO,
  ClientRoutePathVO,
} from "../../shared/src/client/taxonomy_client_vo.js";

type RoutePath = ClientRoutePathVO | string;
function resolvePath(path: RoutePath): string {
  return typeof path === "string" ? path : path.value;
}
import { normalizeErrorEnvelope } from "../../shared/src/client/utility_client_parser.js";
import { buildApiUrl } from "../../shared/src/client/utility_client_url.js";

// ─── Block 1: Module Declaration ───

interface TransportOptions {
  readonly baseUrl?: string;
}

// ─── Block 2: Module Contract ───

export class ClientTransport implements IClientTransportProtocol {
  private readonly baseUrl: string;

  constructor(options?: TransportOptions) {
    this.baseUrl = options?.baseUrl ?? API_BASE_URL_DEFAULT;
  }

  async get<T>(path: RoutePath, signal?: AbortSignal): Promise<T> {
    return this.request<T>("GET", resolvePath(path), undefined, signal);
  }

  async post<T, B = unknown>(
    path: RoutePath,
    body?: B,
    signal?: AbortSignal,
  ): Promise<T> {
    return this.request<T>("POST", resolvePath(path), body, signal);
  }

  // ─── Block 3: Module Helpers ───

  private async request<T>(
    method: string,
    path: string,
    body: unknown,
    callerSignal?: AbortSignal,
  ): Promise<T> {
    const url = buildApiUrl(this.baseUrl, path);
    const timeoutSignal = AbortSignal.timeout(TIMEOUT_DEFAULT_MS);
    const signal = callerSignal
      ? AbortSignal.any([callerSignal, timeoutSignal])
      : timeoutSignal;

    let response: Response;
    try {
      const isFormData = body instanceof FormData;
      const headers: Record<string, string> = isFormData
        ? { Accept: "application/json" }
        : {
            "Content-Type": "application/json",
            Accept: "application/json",
          };
      const fetchBody: BodyInit | undefined =
        body === undefined
          ? undefined
          : isFormData
            ? (body as FormData)
            : JSON.stringify(body);

      response = await fetch(url, {
        method,
        headers,
        body: fetchBody,
        signal,
      });
    } catch (err: unknown) {
      const cause: CauseVO | undefined =
        err instanceof Error ? { value: err } : undefined;
      if (callerSignal?.aborted) {
        throw new NetworkConnectionError(
          { value: "Request cancelled by caller" },
          cause,
        );
      }
      if (
        (err instanceof DOMException && err.name === "AbortError") ||
        timeoutSignal.aborted
      ) {
        throw new NetworkConnectionError(
          { value: "Request timed out" },
          cause,
        );
      }
      throw new NetworkConnectionError(
        {
          value:
            err instanceof Error ? err.message : "Network request failed",
        },
        cause,
      );
    }

    let json: unknown;
    try {
      json = await response.json();
    } catch {
      json = null;
    }

    if (!response.ok) {
      throw normalizeErrorEnvelope(response.status, json);
    }

    return json as T;
  }
}
