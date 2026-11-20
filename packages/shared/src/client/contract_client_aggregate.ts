/**
 * Aggregate contract for the PSD Timelapse client transport layer.
 *
 * `IClientAggregate` is the single facade that surfaces consume. It
 * composes every subsystem protocol into one dependency the DI
 * container wires once. `execute(...)` is the single dispatch entry
 * point; the named methods are convenience facades over it.
 */

import type {
  PsdDocumentInfoVO,
  ProgressSnapshotVO,
  RenderCompletedVO,
  RenderDownloadVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
  InspectFullVO,
  ClientExecuteInput,
  ClientExecuteOutput,
} from "./taxonomy_client_vo.js";

export interface RenderExecutionHandle {
  readonly runId: string;
  readonly state: string;
  readonly inputPath: string;
}

export interface IClientAggregate {
  /** Inspect a PSD file at a given path. */
  inspect(inputPath: string, signal?: AbortSignal): Promise<PsdDocumentInfoVO>;

  /** Inspect a PSD and return full layer metadata. */
  inspectFull(inputPath: string, signal?: AbortSignal): Promise<InspectFullVO>;

  /** Initiate an MP4 timelapse render job. */
  startRender(
    inputPath: string,
    outputPath?: string | null,
    signal?: AbortSignal,
  ): Promise<RenderExecutionHandle>;

  /** Query a single polled view of an active job via `IClientRenderProtocol.getView`. */
  checkProgress(runId: string, signal?: AbortSignal): Promise<ProgressSnapshotVO>;

  /** Fetch final output evidence and metadata for a completed job via `getOutputMeta`. */
  fetchResult(runId: string, signal?: AbortSignal): Promise<RenderOutputMetaVO>;

  /** Cancel an active render job. */
  cancel(runId: string, signal?: AbortSignal): Promise<boolean>;

  /** Retry a failed or cancelled render job. */
  retry(runId: string, signal?: AbortSignal): Promise<RenderExecutionHandle>;

  /** Open a realtime progress stream for a running job (returns unsubscribe function). */
  watchProgress(
    runId: string,
    onStatus: (status: "connecting" | "open" | "closed" | "error") => void,
    onState: (state: { stage: string; terminal: boolean }) => void,
    onProgress: (snapshot: ProgressSnapshotVO) => void,
    onComplete: (meta: RenderOutputMetaVO) => void,
    onError: (err: Error) => void,
  ): () => void;

  /** Probe service connectivity and status. */
  probeHealth(signal?: AbortSignal): Promise<SystemHealthVO>;

  /** Load system settings and output directory configurations. */
  loadConfig(signal?: AbortSignal): Promise<SystemConfigVO>;

  /** Download a completed run's MP4 output. */
  downloadOutput(runId: string, signal?: AbortSignal): Promise<RenderDownloadVO>;

  /** List completed/terminal runs, newest first. */
  listCompletedRuns(signal?: AbortSignal): Promise<readonly RenderCompletedVO[]>;

  /** Upload a PSD file and return the server-side path. */
  uploadFile(file: File, signal?: AbortSignal): Promise<{ path: string }>;

  /** Single dispatch entry point over all client transport operations. */
  execute(input: ClientExecuteInput): Promise<ClientExecuteOutput>;
}
