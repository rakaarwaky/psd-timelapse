import type {
  ApiErrorBody,
  DashboardSnapshot,
  InputPath,
  OutputPath,
} from "./taxonomy_shared_api_vo";

/**
 * Outbound facade aggregate: implemented by `DashboardOrchestrator` in
 * `packages/client/src/agent_dashboard_orchestrator.ts`, consumed by smart
 * surfaces and the React state hook. State classification uses the taxonomy
 * terminal/idle sets so the contract owns the boundary.
 *
 * AES402: exactly one public `execute()` entry point. Per-stage verbs live on
 * `contract_dashboard_protocol`.
 *
 * Implementing agent: `DashboardOrchestrator` (client feature unit).
 */
export interface IDashboardAggregate extends DashboardSnapshot {
  /** Single execution entry point over the dashboard feature. */
  execute(request: DashboardRequest): DashboardResponse;
}

export interface DashboardRequest {
  operation:
    | "setInputPath"
    | "setOutputPath"
    | "inspectPsd"
    | "start"
    | "cancel"
    | "retry"
    | "refreshOutput"
    | "dismissError";
  inputPath?: InputPath;
  outputPath?: OutputPath;
}

export interface DashboardResponse {
  ok: boolean;
  state: DashboardSnapshot | null;
  error: ApiErrorBody | null;
}
