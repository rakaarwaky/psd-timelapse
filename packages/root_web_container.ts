/**
 * Web DI container stub (AES root layer).
 *
 * The legacy client/ orchestrator packages were removed. This stub exists
 * so root_web_main_entry.ts can import it without referencing deleted
 * modules. All 4 page routes (HomepageRoot, QueueRoot, GalleryRoot,
 * StudioRoot) use pure mock data and do not need a live orchestrator.
 */

export function createWebDependencies(): {
  apiClient: null;
  errorHandler: null;
  orchestrator: null;
  tenantProtocol: null;
  tenantAggregate: null;
} {
  return {
    apiClient: null,
    errorHandler: null,
    orchestrator: null,
    tenantProtocol: null,
    tenantAggregate: null,
  };
}