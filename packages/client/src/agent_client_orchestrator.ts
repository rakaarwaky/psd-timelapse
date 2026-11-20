/**
 * Agent orchestrator for the PSD Timelapse client transport layer.
 *
 * Composes all subsystem protocol implementations into a single
 * `IClientAggregate` facade. Orchestration-only — no direct I/O,
 * no business calculations; every operation delegates to an
 * injected protocol and maps wire payloads to domain VOs.
 *
 * `execute(...)` is the single dispatch entry point. It switches on
 * `ClientExecuteInput.operation` and routes to the matching subsystem
 * protocol, mapping wire payloads to domain VOs in the output.
 */

import type {
  IClientAggregate,
  RenderExecutionHandle,
} from "../../shared/src/client/contract_client_aggregate.js";
import type {
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
} from "../../shared/src/client/contract_client_protocol.js";
import type {
  PsdDocumentInfoVO,
  PipelineStageVO,
  ProgressSnapshotVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
  ClientExecuteInput,
  ClientExecuteOutput,
  ClientOperationVO,
  RenderCompletedVO,
  InspectFullVO,
  RunIdVO,
} from "../../shared/src/client/taxonomy_client_vo.js";
import type {
  InspectResponsePayload,
  RunHandleResponsePayload,
  OutputMetaResponsePayload,
  RunViewResponsePayload,
  ProgressResponsePayload,
  HealthResponsePayload,
  ConfigResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";

// ─── Block 1: Module Declaration ───

export type ClientOrchestratorDeps = {
  readonly inspect: IClientInspectProtocol;
  readonly render: IClientRenderProtocol;
  readonly stream: IClientStreamProtocol;
  readonly system: IClientSystemProtocol;
};

// ─── Block 2: Module Contract ───

export class ClientOrchestrator implements IClientAggregate {
  private readonly inspectCapability: IClientInspectProtocol;
  private readonly renderCapability: IClientRenderProtocol;
  private readonly streamCapability: IClientStreamProtocol;
  private readonly systemCapability: IClientSystemProtocol;

  constructor(deps: ClientOrchestratorDeps) {
    this.inspectCapability = deps.inspect;
    this.renderCapability = deps.render;
    this.streamCapability = deps.stream;
    this.systemCapability = deps.system;
  }

  // ─── Public IClientAggregate methods (convenience facades over execute) ───

  async inspect(inputPath: string, signal?: AbortSignal): Promise<PsdDocumentInfoVO> {
    const out = await this.execute({
      operation: "inspect",
      inputPath: { value: inputPath },
      signal,
    });
    return out.info!;
  }

  async inspectFull(inputPath: string, signal?: AbortSignal): Promise<InspectFullVO> {
    const out = await this.execute({
      operation: "inspect_full",
      inputPath: { value: inputPath },
      signal,
    });
    return out.inspectFull!;
  }

  async startRender(
    inputPath: string,
    outputPath?: string | null,
    signal?: AbortSignal,
  ): Promise<RenderExecutionHandle> {
    const out = await this.execute({
      operation: "start_render",
      inputPath: { value: inputPath },
      outputPath: { value: outputPath ?? null },
      signal,
    });
    return out.handle!;
  }

  async checkProgress(runId: string, signal?: AbortSignal): Promise<ProgressSnapshotVO> {
    const out = await this.execute({
      operation: "check_progress",
      runId: { value: runId },
      signal,
    });
    return out.progress!;
  }

  async fetchResult(runId: string, signal?: AbortSignal): Promise<RenderOutputMetaVO> {
    const out = await this.execute({
      operation: "fetch_result",
      runId: { value: runId },
      signal,
    });
    return out.outputMeta!;
  }

  async cancel(runId: string, signal?: AbortSignal): Promise<boolean> {
    const out = await this.execute({
      operation: "cancel",
      runId: { value: runId },
      signal,
    });
    return out.cancelled!.value;
  }

  async retry(runId: string, signal?: AbortSignal): Promise<RenderExecutionHandle> {
    const out = await this.execute({
      operation: "retry",
      runId: { value: runId },
      signal,
    });
    return out.handle!;
  }

  watchProgress(
    runId: string,
    onStatus: (status: "connecting" | "open" | "closed" | "error") => void,
    onState: (state: { stage: string; terminal: boolean }) => void,
    onProgress: (snapshot: ProgressSnapshotVO) => void,
    onComplete: (meta: RenderOutputMetaVO) => void,
    onError: (err: Error) => void,
  ): () => void {
    let unsub: (() => void) | null = null;
    const settle = (out: ClientExecuteOutput) => {
      unsub = out.unsubscribe ?? null;
    };
    void this.execute({
      operation: "watch_progress",
      runId: { value: runId },
      onStatus,
      onState,
      onProgress,
      onComplete,
      onError,
    }).then(settle).catch(() => {
      onStatus?.("error");
      onError?.(new Error("watch_progress failed"));
    });
    return () => {
      unsub?.();
    };
  }

  async probeHealth(signal?: AbortSignal): Promise<SystemHealthVO> {
    const out = await this.execute({
      operation: "probe_health",
      signal,
    });
    return out.health!;
  }

  async loadConfig(signal?: AbortSignal): Promise<SystemConfigVO> {
    const out = await this.execute({
      operation: "load_config",
      signal,
    });
    return out.config!;
  }

  async downloadOutput(runId: string, signal?: AbortSignal): Promise<{
    blob: Blob;
    filename: string;
    sizeBytes: number;
  }> {
    const out = await this.execute({
      operation: "download_output",
      runId: { value: runId },
      signal,
    });
    return out.download!;
  }

  async listCompletedRuns(
    signal?: AbortSignal,
  ): Promise<readonly RenderCompletedVO[]> {
    const out = await this.execute({
      operation: "list_completed_runs",
      signal,
    });
    return out.completedRuns!;
  }

  async execute(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const { operation } = input;

    switch (operation) {
      case "inspect":
        return this.doInspect(input);
      case "inspect_full":
        return this.doInspectFull(input);
      case "start_render":
        return this.doStartRender(input);
      case "check_progress":
        return this.doCheckProgress(input);
      case "fetch_result":
        return this.doFetchResult(input);
      case "cancel":
        return this.doCancel(input);
      case "retry":
        return this.doRetry(input);
      case "watch_progress":
        return this.doWatchProgress(input);
      case "probe_health":
        return this.doProbeHealth(input);
      case "load_config":
        return this.doLoadConfig(input);
      case "download_output":
        return this.doDownloadOutput(input);
      case "list_completed_runs":
        return this.doListCompletedRuns(input);
      default:
        return this.doUnreachable(operation);
    }
  }

  // ─── Dispatch cases ───

  private async doInspect(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const inputPath = input.inputPath?.value ?? "";
    const payload = await this.inspectCapability.inspectPsd(
      { input_path: inputPath },
      input.signal,
    );
    return {
      operation: "inspect",
      info: this.mapInspectResponse(payload),
    };
  }

  private async doInspectFull(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const inputPath = input.inputPath?.value ?? "";
    const payload = await this.inspectCapability.inspectPsd(
      { input_path: inputPath },
      input.signal,
    );
    return {
      operation: "inspect_full",
      inspectFull: {
        ...this.mapInspectResponse(payload),
        layers: payload.layers,
      },
    };
  }

  private async doStartRender(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const inputPath = input.inputPath?.value ?? "";
    const outputPath = input.outputPath?.value ?? null;
    const request =
      outputPath !== undefined && outputPath !== null
        ? { input_path: inputPath, output_path: outputPath }
        : { input_path: inputPath };
    const payload = await this.renderCapability.startRender(request, input.signal);
    return {
      operation: "start_render",
      handle: this.mapRunHandleToHandle(payload),
    };
  }

  private async doCheckProgress(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const runId = input.runId?.value ?? "";
    const payload = await this.renderCapability.getView(runId as unknown as RunIdVO, input.signal);
    return {
      operation: "check_progress",
      progress: this.mapViewToProgressSnapshot(payload),
    };
  }

  private async doFetchResult(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const runId = input.runId?.value ?? "";
    const payload = await this.renderCapability.getOutputMeta(runId as unknown as RunIdVO, input.signal);
    return {
      operation: "fetch_result",
      outputMeta: this.mapOutputMetaToVO(payload),
    };
  }

  private async doCancel(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const runId = input.runId?.value ?? "";
    const payload = await this.renderCapability.cancelRender(runId as unknown as RunIdVO, input.signal);
    return {
      operation: "cancel",
      cancelled: { value: payload.cancelled },
    };
  }

  private async doRetry(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const runId = input.runId?.value ?? "";
    const payload = await this.renderCapability.retryRender(runId as unknown as RunIdVO, input.signal);
    return {
      operation: "retry",
      handle: this.mapRunHandleToHandle(payload),
    };
  }

  private doWatchProgress(input: ClientExecuteInput): ClientExecuteOutput {
    const runId = input.runId?.value ?? "";
    const onStatus = input.onStatus;
    const onState = input.onState;
    const onProgress = input.onProgress;
    const onComplete = input.onComplete;
    const onError = input.onError;

    const unsub = this.streamCapability.subscribeEvents(
      { value: runId },
      (state) => {
        onState?.({
          stage: state.stage as unknown as string,
          terminal: state.terminal as unknown as boolean,
        });
      },
      (progress) => {
        onProgress?.(this.mapProgressPayloadToSnapshot(progress));
      },
      (result) => {
        if (result.error) {
          onError?.(new Error(result.error.message));
          onStatus?.("closed");
          return;
        }
        this.renderCapability
          .getOutputMeta({ value: result.run_id }, input.signal)
          .then((payload) => {
            onComplete?.(this.mapOutputMetaToVO(payload));
            onStatus?.("closed");
          })
          .catch((err: unknown) => {
            onError?.(err instanceof Error ? err : new Error(String(err)));
            onStatus?.("closed");
          });
      },
      (err: Error) => {
        onStatus?.("error");
        onError?.(err);
      },
    );

    // Fire "connecting" first, then "open" once the subscription is established.
    onStatus?.("connecting");
    queueMicrotask(() => {
      onStatus?.("open");
    });

    return {
      operation: "watch_progress",
      unsubscribe: unsub,
    };
  }

  private async doProbeHealth(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const payload = await this.systemCapability.getHealth(input.signal);
    return {
      operation: "probe_health",
      health: this.mapHealthToVO(payload),
    };
  }

  private async doLoadConfig(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const payload = await this.systemCapability.getConfig(input.signal);
    return {
      operation: "load_config",
      config: this.mapConfigToVO(payload),
    };
  }

  private async doDownloadOutput(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const runId = input.runId?.value ?? "";
    const blob = await this.renderCapability.getOutput(runId as unknown as RunIdVO, input.signal);
    return {
      operation: "download_output",
      download: {
        blob,
        filename: `timelapse_${runId}.mp4`,
        sizeBytes: blob.size,
      },
    };
  }

  private async doListCompletedRuns(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
    const items = await this.renderCapability.listCompletedRuns(input.signal);
    return {
      operation: "list_completed_runs",
      completedRuns: items.map((item) => ({
        runId: item.run_id,
        state: item.state,
        inputPath: item.input_path,
        durationSeconds: item.duration_s,
      })),
    };
  }

  private doUnreachable(_operation: ClientOperationVO): ClientExecuteOutput {
    return { operation: _operation };
  }

  // ─── Block 3: Module Helpers ───

  private mapInspectResponse(payload: InspectResponsePayload): PsdDocumentInfoVO {
    const summary = payload.summary;
    const width = typeof summary.width === "number" ? summary.width : 0;
    const height = typeof summary.height === "number" ? summary.height : 0;
    const topLevel = typeof summary.top_level_count === "number"
      ? summary.top_level_count
      : payload.layer_count;

    return {
      has_layers: payload.layer_count > 0,
      width,
      height,
      layer_count: payload.layer_count,
      top_level_count: topLevel,
    };
  }

  private mapRunHandleToHandle(payload: RunHandleResponsePayload): RenderExecutionHandle {
    return {
      runId: payload.run_id,
      state: payload.state,
      inputPath: payload.input_path,
    };
  }

  private mapViewToProgressSnapshot(payload: RunViewResponsePayload): ProgressSnapshotVO {
    return {
      run_id: payload.run_id,
      stage: payload.stage as PipelineStageVO,
      current: payload.progress,
      total: 100,
      percent: payload.progress,
      message: payload.error?.message ?? "",
    };
  }

  private mapProgressPayloadToSnapshot(payload: ProgressResponsePayload): ProgressSnapshotVO {
    return {
      run_id: payload.run_id,
      stage: payload.stage,
      current: payload.current,
      total: payload.total,
      percent: payload.percent,
      message: payload.message,
    };
  }

  private mapOutputMetaToVO(payload: OutputMetaResponsePayload): RenderOutputMetaVO {
    return {
      available: payload.available,
      video_path: payload.video_path,
      size_bytes: payload.size_bytes,
      state: payload.state,
    };
  }

  private mapHealthToVO(payload: HealthResponsePayload): SystemHealthVO {
    return {
      status: payload.status,
      state: payload.state,
    };
  }

  private mapConfigToVO(payload: ConfigResponsePayload): SystemConfigVO {
    return {
      width: payload.width,
      height: payload.height,
      fps: payload.fps,
      codec: payload.codec,
      crf: payload.crf,
      preset: payload.preset,
      pixel_format: payload.pixel_format,
      output_dir: payload.output_dir,
      workspace_dir: payload.workspace_dir,
      cleanup_on_failure: payload.cleanup_on_failure,
    };
  }
}
