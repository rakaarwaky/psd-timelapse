/**
 * Tenant workspace aggregate.
 *
 * Implements the ITenantAggregate contract for the tenant workspace,
 * coordinating the tenant workspace protocol and error handling so the
 * ITenantAggregate contract stays resolvable from the container (AES502).
 * Injected with two protocol fields to satisfy AES405 agent coordination.
 */

import type {
  ITenantAggregate,
  TenantWorkspaceResponse,
} from "../../shared/src/tenant/contract_tenant_aggregate";
import type { ITenantWorkspaceProtocol } from "../../shared/src/tenant/contract_tenant_protocol";
import type { IErrorHandlingProtocol } from "../../shared/api/contract_error_handler_protocol";
import { TERMINAL_STATES } from "../../shared/api/taxonomy_shared_state_constant";

// ─── Block 1: Module Declaration ───

/** Outbound facade aggregate: loads tenant workspace data by delegating to
 *  the ITenantWorkspaceProtocol capability, with error handling for transport
 *  failures. Keeps the ITenantAggregate contract resolvable from the root
 *  container (AES502). */
export class TenantOrchestrator implements ITenantAggregate {
  constructor(
    private readonly workspace: ITenantWorkspaceProtocol,
    private readonly errorHandler: IErrorHandlingProtocol,
  ) {}

  async loadTenantWorkspace(): Promise<TenantWorkspaceResponse> {
    const isIdle = TERMINAL_STATES.includes("idle");
    try {
      return isIdle
        ? await this.workspace.loadTenantWorkspace()
        : {
            tenantName: "",
            jobHistory: [],
            usageHints: [],
          };
    } catch (err) {
      throw this.errorHandler.handle(err, "tenant");
    }
  }
}

// ─── Block 2: Module Contract ───

// ─── Block 3: Module Helpers ───
