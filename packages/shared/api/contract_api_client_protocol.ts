import type {
  CancelResponse,
  HealthResponse,
  InputPath,
  OutputMeta,
  OutputPath,
  ProgressSnapshot,
  RunHandle,
  RunId,
  RunResult,
  SystemConfig,
  InspectResult,
} from "./taxonomy_shared_api_vo";

/** Inbound port interface: implemented by Capabilities, consumed by Agent. */
export interface IDashboardApiProtocol {
  health(): Promise<HealthResponse>;
  config(): Promise<SystemConfig>;
  inspect(inputPath: InputPath): Promise<InspectResult>;
  startRender(
    inputPath: InputPath,
    outputPath?: OutputPath,
  ): Promise<RunHandle>;
  progress(runId: RunId): Promise<ProgressSnapshot>;
  result(runId: RunId): Promise<RunResult>;
  cancel(runId: RunId): Promise<CancelResponse>;
  retry(runId: RunId): Promise<RunHandle>;
  outputMeta(runId: RunId): Promise<OutputMeta>;
}
