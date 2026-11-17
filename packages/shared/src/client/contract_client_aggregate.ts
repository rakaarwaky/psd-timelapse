/**
 * Aggregate contract for the PSD Timelapse client transport layer.
 *
 * `IClientAggregate` is the single facade that surfaces consume. It
 * composes every subsystem protocol into one dependency the DI
 * container wires once.
 */

import type {
  PsdDocumentInfoVO,
  ProgressSnapshotVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
} from "./taxonomy_client_vo.js";

export interface RenderExecutionHandle {
  readonly runId: string;
  readonly state: string;
  readonly inputPath: string;
}

export interface IClientAggregate {
  /** Inspect a PSD file at a given path. */
  inspect(inputPath: string, signal?: AbortSignal): Promise<PsdDocumentInfoVO>;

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
}
