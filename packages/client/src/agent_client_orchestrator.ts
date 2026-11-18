/**
 * Agent orchestrator for the PSD Timelapse client transport layer.
 *
 * Composes all subsystem capability protocols into a single
 * `IClientAggregate` facade. Orchestration-only — no direct I/O,
 * no business calculations; every operation delegates to an
 * injected protocol and maps wire payloads to domain VOs.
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
  RenderCompletedVO,
  RenderDownloadVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
  InspectFullVO,
} from "../../shared/src/client/taxonomy_client_vo.js";
import type {
  InspectResponsePayload,
  RunHandleResponsePayload,
  OutputMetaResponsePayload,
  RunViewResponsePayload,
  ProgressResponsePayload,
  RunResultResponsePayload,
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

  async inspect(inputPath: string, signal?: AbortSignal): Promise<PsdDocumentInfoVO> {
    const payload = await this.inspectCapability.inspectPsd(
      { input_path: inputPath },
      signal,
    );
    return this.mapInspectResponse(payload);
  }

  async inspectFull(inputPath: string, signal?: AbortSignal): Promise<InspectFullVO> {
    const payload = await this.inspectCapability.inspectPsd(
      { input_path: inputPath },
      signal,
    );
    return {
      ...this.mapInspectResponse(payload),
      layers: payload.layers,
    };
  }

  async startRender(
    inputPath: string,
    outputPath?: string | null,
    signal?: AbortSignal,
  ): Promise<RenderExecutionHandle> {
    const request =
      outputPath !== undefined && outputPath !== null
        ? { input_path: inputPath, output_path: outputPath }
        : { input_path: inputPath };
    const payload = await this.renderCapability.startRender(request, signal);
    return this.mapRunHandleToHandle(payload);
  }

  async checkProgress(runId: string, signal?: AbortSignal): Promise<ProgressSnapshotVO> {
    const payload = await this.renderCapability.getView(runId, signal);
    return this.mapViewToProgressSnapshot(payload);
  }

  async fetchResult(runId: string, signal?: AbortSignal): Promise<RenderOutputMetaVO> {
    const payload = await this.renderCapability.getOutputMeta(runId, signal);
    return this.mapOutputMetaToVO(payload);
  }

  async cancel(runId: string, signal?: AbortSignal): Promise<boolean> {
    const payload = await this.renderCapability.cancelRender(runId, signal);
    return payload.cancelled;
  }

  async retry(runId: string, signal?: AbortSignal): Promise<RenderExecutionHandle> {
    const payload = await this.renderCapability.retryRender(runId, signal);
    return this.mapRunHandleToHandle(payload);
  }

  watchProgress(
    runId: string,
    onStatus: (status: "connecting" | "open" | "closed" | "error") => void,
    onState: (state: { stage: string; terminal: boolean }) => void,
    onProgress: (snapshot: ProgressSnapshotVO) => void,
    onComplete: (meta: RenderOutputMetaVO) => void,
    onError: (err: Error) => void,
  ): () => void {
    onStatus("connecting");

    const stateCb = (state: { stage: string; run_id: string; terminal: boolean }) => {
      onState({ stage: state.stage, terminal: state.terminal });
    };

    const progressCb = (progress: ProgressResponsePayload) => {
      onProgress(this.mapProgressPayloadToSnapshot(progress));
    };

    const terminalCb = (result: RunResultResponsePayload) => {
      if (result.error) {
        onError(new Error(result.error.message));
        onStatus("closed");
        return;
      }
      this.renderCapability
        .getOutputMeta(result.run_id)
        .then((payload) => {
          onComplete(this.mapOutputMetaToVO(payload));
          onStatus("closed");
        })
        .catch((err: unknown) => {
          onError(err instanceof Error ? err : new Error(String(err)));
          onStatus("closed");
        });
    };

    const errorCb = (err: Error) => {
      onStatus("error");
      onError(err);
    };

    const unsub = this.streamCapability.subscribeEvents(
      runId,
      stateCb,
      progressCb,
      terminalCb,
      errorCb,
    );

    // Fire "open" only after subscription is successfully established.
    queueMicrotask(() => {
      onStatus("open");
    });

    return unsub;
  }

  async probeHealth(signal?: AbortSignal): Promise<SystemHealthVO> {
    const payload = await this.systemCapability.getHealth(signal);
    return this.mapHealthToVO(payload);
  }

  async loadConfig(signal?: AbortSignal): Promise<SystemConfigVO> {
    const payload = await this.systemCapability.getConfig(signal);
    return this.mapConfigToVO(payload);
  }

  async downloadOutput(runId: string, signal?: AbortSignal): Promise<RenderDownloadVO> {
    // getOutput returns Blob only; Content-Disposition is not carried.
    // Filename defaults to timelapse_<runId>.mp4 per the design contract.
    const blob = await this.renderCapability.getOutput(runId, signal);
    return {
      blob,
      filename: `timelapse_${runId}.mp4`,
      sizeBytes: blob.size,
    };
  }

  async listCompletedRuns(signal?: AbortSignal): Promise<readonly RenderCompletedVO[]> {
    const items = await this.renderCapability.listCompletedRuns(signal);
    return items.map((item) => ({
      runId: item.run_id,
      state: item.state,
      inputPath: item.input_path,
      durationSeconds: item.duration_s,
    }));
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