/**
 * Aggregate contract for the PSD Timelapse client transport layer.
 *
 * `IClientAggregate` is the single facade that surfaces consume. It
 * composes every subsystem protocol into one dependency the DI
 * container wires once.
 */

import type { InspectInputRequest, StartRenderRequest } from "./taxonomy_client_request.js";
import type {
  HealthResponsePayload,
  ConfigResponsePayload,
  InspectResponsePayload,
  RunHandleResponsePayload,
  ProgressResponsePayload,
  RunResultResponsePayload,
  CancelResponsePayload,
  OutputMetaResponsePayload,
} from "./taxonomy_client_response.js";
import type { ProgressSnapshotVO } from "./taxonomy_client_vo.js";

export interface IClientAggregate {
  inspect(request: InspectInputRequest): Promise<InspectResponsePayload>;
  startRender(request: StartRenderRequest): Promise<RunHandleResponsePayload>;
  checkProgress(runId: string): Promise<ProgressResponsePayload>;
  fetchResult(runId: string): Promise<RunResultResponsePayload>;
  cancel(runId: string): Promise<CancelResponsePayload>;
  retry(runId: string): Promise<RunHandleResponsePayload>;
  watchProgress(
    runId: string,
    onProgress: (snapshot: ProgressSnapshotVO) => void,
    onTerminal: (result: RunResultResponsePayload) => void,
  ): { close(): void };
  probeHealth(): Promise<HealthResponsePayload>;
  loadConfig(): Promise<ConfigResponsePayload>;
  getOutputMeta(runId: string): Promise<OutputMetaResponsePayload>;
}
