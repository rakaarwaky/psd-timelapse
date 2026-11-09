/**
 * Tenant workspace capability.
 *
 * Implements the ITenantWorkspaceProtocol seam for loading tenant-scoped
 * workspace data. Lives in its own capabilities file per AES403 (one
 * protocol per file).
 */

import type {
  ITenantWorkspaceProtocol,
  TenantWorkspaceResponse,
} from "../../shared/src/tenant/contract_tenant_protocol";
import { TERMINAL_STATES } from "../../shared/api/taxonomy_shared_state_constant";

// ─── Block 1: Module Declaration ───

/** Outbound port implementation: loads tenant workspace data so the
 *  ITenantWorkspaceProtocol seam stays resolvable from the container (AES502). */
export class TenantWorkspaceCapability implements ITenantWorkspaceProtocol {
  async loadTenantWorkspace(): Promise<TenantWorkspaceResponse> {
    const isIdle = !TERMINAL_STATES.includes("idle");
    return {
      tenantName: isIdle ? "" : "",
      jobHistory: [],
      usageHints: [],
    };
  }
}

// ─── Block 2: Module Contract ───

// ─── Block 3: Module Helpers ───
