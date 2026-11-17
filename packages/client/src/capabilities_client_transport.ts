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
import { normalizeErrorEnvelope } from "../../shared/src/client/utility_client_parser.js";
import { buildApiUrl } from "../../shared/src/client/utility_client_url.js";

// ── Type Definitions ─────────────────────────────────────

interface TransportOptions {
  readonly baseUrl?: string;
}

// ── Protocol Implementation ──────────────────────────────

export class ClientTransport implements IClientTransportProtocol {
  private readonly baseUrl: string;

  constructor(options?: TransportOptions) {
    this.baseUrl = options?.baseUrl ?? API_BASE_URL_DEFAULT;
  }

  async get<T>(path: string, signal?: AbortSignal): Promise<T> {
    return this.request<T>("GET", path, undefined, signal);
  }

  async post<T, B = unknown>(path: string, body?: B, signal?: AbortSignal): Promise<T> {
    return this.request<T>("POST", path, body, signal);
  }

  // ── Inherent Implementation & Internal Helpers ───────────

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
      response = await fetch(url, {
        method,
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal,
      });
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === "AbortError") {
        throw new NetworkConnectionError("Request timed out", err);
      }
      throw new NetworkConnectionError(
        err instanceof Error ? err.message : "Network request failed",
        err,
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
