import type {
  CancelResponse,
  HealthResponse,
  InspectResult,
  OutputMeta,
  ProgressSnapshot,
  RunHandle,
  RunResult,
  SystemConfig,
} from "./taxonomy_shared_api_vo";

/** Inbound port interface: implemented by Capabilities, consumed by Agent. */
export interface DashboardApi {
  health(): Promise<HealthResponse>;
  config(): Promise<SystemConfig>;
  inspect(inputPath: string): Promise<InspectResult>;
  startRender(inputPath: string, outputPath?: string): Promise<RunHandle>;
  progress(runId: string): Promise<ProgressSnapshot>;
  result(runId: string): Promise<RunResult>;
  cancel(runId: string): Promise<CancelResponse>;
  retry(runId: string): Promise<RunHandle>;
  outputMeta(runId: string): Promise<OutputMeta>;
}
