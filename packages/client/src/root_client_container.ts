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
import { ClientUpload } from "./capabilities_client_upload.js";
import { ClientOrchestrator } from "./agent_client_orchestrator.js";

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
  const upload = new ClientUpload({ transport });
  return new ClientOrchestrator({ inspect, render, stream, system, upload });
}