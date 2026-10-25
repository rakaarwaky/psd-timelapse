import type { DashboardSnapshot } from "./taxonomy_shared_api_vo";

/**
 * Outbound facade interface: implemented by the Agent orchestrator,
 * consumed by smart surfaces and the React state hook.
 */
export interface DashboardController extends DashboardSnapshot {
  setInputPath(path: string): void;
  setOutputPath(path: string): void;
  inspectPsd(): Promise<void>;
  start(): Promise<void>;
  cancel(): Promise<void>;
  retry(): Promise<void>;
  refreshOutput(): Promise<void>;
  dismissError(): void;
}
