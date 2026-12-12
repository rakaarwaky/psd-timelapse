/**
 * PSD upload capability for the PSD Timelapse client.
 *
 * Sends the picked File to the server's `/api/upload` endpoint via
 * multipart/form-data and returns the server-side path.
 */

import type { IClientUploadProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { UploadFileResponsePayload } from "../../shared/src/client/taxonomy_client_response.js";
import { ClientError } from "../../shared/src/client/taxonomy_client_error.js";
import { ROUTE_UPLOAD } from "../../shared/src/client/taxonomy_client_constant.js";

// ─── Block 1: Module Declaration ───

type UploadDeps = {
  readonly transport: IClientTransportProtocol;
};

// ─── Block 2: Module Contract ───

export class ClientUpload implements IClientUploadProtocol {
  private readonly transport: IClientTransportProtocol;

  constructor(deps: UploadDeps) {
    this.transport = deps.transport;
  }

  async uploadFile(
    file: File,
    signal?: AbortSignal,
  ): Promise<UploadFileResponsePayload> {
    this.validateUploadFile(file);
    const form = new FormData();
    form.append("file", file);
    return this.transport.post<UploadFileResponsePayload, FormData>(
      { value: ROUTE_UPLOAD },
      form,
      signal,
    );
  }

  // ─── Block 3: Module Helpers ───

  private validateUploadFile(file: File): void {
    if (!file.name || !file.name.toLowerCase().endsWith(".psd")) {
      throw new ClientError(
        { value: "Only .psd files can be uploaded" },
        { value: "INVALID_INPUT" },
        { value: false },
      );
    }
  }
}
