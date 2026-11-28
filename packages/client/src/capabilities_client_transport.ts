/**
 * HTTP transport capability for the PSD Timelapse client.
 *
 * Wraps global `fetch` with base URL, default headers, abort signal
 * composition, JSON decoding, and error envelope normalization.
 */

import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import {
  API_BASE_URL_DEFAULT,
  AUTHORIZATION_HEADER_ENV_VAR,
  CSRF_HEADER_ENV_VAR,
  CSRF_TOKEN_ENV_VAR,
  TIMEOUT_DEFAULT_MS,
} from "../../shared/src/client/taxonomy_client_constant.js";
import { NetworkConnectionError } from "../../shared/src/client/taxonomy_client_error.js";
import type {
  CauseVO,
  ClientRoutePathVO,
} from "../../shared/src/client/taxonomy_client_vo.js";
import {
  getSessionToken,
} from "../../auth/src/common/utility_auth_session.js";
import { normalizeErrorEnvelope } from "../../shared/src/client/utility_client_parser.js";
import { buildApiUrl } from "../../shared/src/client/utility_client_url.js";

type RoutePath = ClientRoutePathVO | string;
function resolvePath(path: RoutePath): string {
  return typeof path === "string" ? path : path.value;
}

// ─── Block 1: Module Declaration ───

interface TransportOptions {
  readonly baseUrl?: string;
}

/**
 * Read one operator-configured secret from the environment. Returns "" when
 * unset so the local loopback profile sends no auth headers at all. Reads
 * `globalThis.process.env` (Node/tests) and falls back to an empty string in
 * the browser bundle, where secrets are injected at build time instead.
 */
function readEnv(name: string): string {
  const proc = (globalThis as { process?: { env?: Record<string, string | undefined> } })
    .process;
  return proc?.env?.[name]?.trim() ?? "";
}

// ─── Block 2: Module Contract ───

/** Read the bearer token stored by the login surface at request time.
 * Returns "" when no token is in sessionStorage (logged out, or not supported).
 */
function sessionAuthToken(): string {
  if (typeof sessionStorage === "undefined") return "";
  return sessionStorage.getItem("pt_auth_token") ?? "";
}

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
      // Mutating backend calls carry a bearer token and CSRF token when the
      // operator configured them. Both are opt-in: with neither set (the
      // local loopback default) the header set is unchanged.
      // Prefer a session token stored by the login surface at request time;
      // fall back to the operator-configured env var when no session exists.
      const authToken =
        sessionAuthToken() || readEnv(AUTHORIZATION_HEADER_ENV_VAR);
      if (authToken) {
        headers.Authorization = `Bearer ${authToken}`;
      }
      const csrfToken = readEnv(CSRF_TOKEN_ENV_VAR);
      if (csrfToken) {
        headers[CSRF_HEADER_ENV_VAR] = csrfToken;
      }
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
