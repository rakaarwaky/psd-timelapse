/**
 * DI composition root for the PSD Timelapse client transport layer.
 *
 * `createClientAggregate` is the single wiring entry point that surfaces
 * consume. It constructs the transport, domain capabilities, and
 * orchestrator in one pass with no global mutable state.
 */

import type {
  IClientAggregate,
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
  IClientTransportProtocol,
} from "../../shared/src/client/index.js";
import { ClientTransport } from "./capabilities_client_transport.js";
import { ClientInspect } from "./capabilities_client_inspect.js";
import { ClientRender } from "./capabilities_client_render.js";
import { ClientStream } from "./capabilities_client_stream.js";
import { ClientSystem } from "./capabilities_client_system.js";
import { ClientOrchestrator } from "./agent_client_orchestrator.js";

// ── Taxonomy (AES501) ──────────────────────────────────────
import { ClientError } from "../../shared/src/client/taxonomy_client_error.js";
import {
  API_BASE_URL_DEFAULT,
  TIMEOUT_DEFAULT_MS,
} from "../../shared/src/client/taxonomy_client_constant.js";

// ── Utilities (AES504) ─────────────────────────────────────
import {
  parseSseChunk,
  parseJsonSafely,
  normalizeErrorEnvelope,
} from "../../shared/src/client/utility_client_parser.js";
import { formatRoute, buildApiUrl, appendQueryParams } from "../../shared/src/client/utility_client_url.js";

// ── Contracts (AES502) ─────────────────────────────────────
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate.js";
import type {
  IClientTransportProtocol,
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
} from "../../shared/src/client/contract_client_protocol.js";

// ─── Block 1: Module Declaration ───

export interface ClientContainerConfig {
  readonly baseUrl?: string;
}

// ─── Block 2: Module Contract ───

export function createClientAggregate(
  config?: ClientContainerConfig,
): IClientAggregate {
  const transport = new ClientTransport(
    config?.baseUrl !== undefined ? { baseUrl: config.baseUrl } : undefined,
  );
  const inspect = new ClientInspect({ transport });
  const render = new ClientRender({
    transport,
    ...(config?.baseUrl !== undefined ? { baseUrl: config.baseUrl } : {}),
  });
  // Stream takes baseUrl (not transport) because SSE needs raw ReadableStream access
  const stream = new ClientStream(
    config?.baseUrl !== undefined ? { baseUrl: config.baseUrl } : undefined,
  );
  const system = new ClientSystem({ transport });
  return new ClientOrchestrator({ inspect, render, stream, system });
}