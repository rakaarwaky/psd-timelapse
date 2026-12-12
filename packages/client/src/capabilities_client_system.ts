/**
 * System health and configuration capability for the PSD Timelapse client.
 *
 * Delegates to transport GET calls for `/health` and `/config`.
 */

import type { IClientSystemProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type {
  ConfigResponsePayload,
  HealthResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import {
  ROUTE_CONFIG,
  ROUTE_HEALTH,
} from "../../shared/src/client/taxonomy_client_constant.js";

// ─── Block 1: Module Declaration ───

type SystemDeps = {
  readonly transport: IClientTransportProtocol;
};

// ─── Block 2: Module Contract ───

export class ClientSystem implements IClientSystemProtocol {
  private readonly transport: IClientTransportProtocol;

  constructor(deps: SystemDeps) {
    this.transport = deps.transport;
  }

  async getHealth(signal?: AbortSignal): Promise<HealthResponsePayload> {
    return this.transport.get<HealthResponsePayload>(
      { value: ROUTE_HEALTH },
      signal,
    );
  }

  // ─── Block 3: Module Helpers ───
  async getConfig(signal?: AbortSignal): Promise<ConfigResponsePayload> {
    return this.transport.get<ConfigResponsePayload>(
      { value: ROUTE_CONFIG },
      signal,
    );
  }
}
