/**
 * PSD document inspection capability for the PSD Timelapse client.
 *
 * Validates input path before dispatch and delegates to transport
 * for the `/inspect` POST call.
 */

import type { IClientInspectProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { InspectInputRequest } from "../../shared/src/client/taxonomy_client_request.js";
import type { InspectResponsePayload } from "../../shared/src/client/taxonomy_client_response.js";
import { ClientError } from "../../shared/src/client/taxonomy_client_error.js";
import { ROUTE_INSPECT } from "../../shared/src/client/taxonomy_client_constant.js";

// ─── Block 1: Module Declaration ───

type InspectDeps = {
  readonly transport: IClientTransportProtocol;
};

// ─── Block 2: Module Contract ───

export class ClientInspect implements IClientInspectProtocol {
  private readonly transport: IClientTransportProtocol;

  constructor(deps: InspectDeps) {
    this.transport = deps.transport;
  }

  async inspectPsd(
    request: InspectInputRequest,
    signal?: AbortSignal,
  ): Promise<InspectResponsePayload> {
    this.validateInputPath(request.input_path);
    return this.transport.post<InspectResponsePayload, InspectInputRequest>(
      { value: ROUTE_INSPECT },
      request,
      signal,
    );
  }

  // ─── Block 3: Module Helpers ───

  private validateInputPath(inputPath: string): void {
    if (!inputPath || !inputPath.trim()) {
      throw new ClientError(
        { value: "input_path must be a non-empty string" },
        { value: "INVALID_INPUT" },
        { value: false },
      );
    }
  }
}
