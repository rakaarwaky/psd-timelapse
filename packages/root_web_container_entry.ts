/**
 * Execute-dispatch helpers for the PSD Timelapse AES root layer.
 *
 * Single entry point over IClientAggregate. Centralizes every client
 * aggregate call so smart containers never touch removed direct methods.
 */

import type { IClientAggregate } from "./shared/src/client/contract_client_aggregate.js";
import type {
  InspectFullVO,
  RenderCompletedVO,
  RenderDownloadVO,
} from "./shared/src/client/taxonomy_client_vo.js";
import type { ProgressSnapshot } from "./queue/src/surface_queue_component";

export async function listCompletedRuns(
  client: IClientAggregate,
): Promise<RenderCompletedVO[]> {
  const out = await client.execute({ operation: "list_completed_runs" });
  return [...(out.completedRuns ?? [])];
}

export async function startRender(
  client: IClientAggregate,
  inputPath: string,
): Promise<{ runId: string }> {
  const out = await client.execute({
    operation: "start_render",
    inputPath: { value: inputPath },
  });
  const handleRunId = out.handle?.runId;
  const runId =
    typeof handleRunId === "string"
      ? handleRunId
      : ((handleRunId as unknown as { value?: string } | undefined)?.value ?? "");
  return { runId };
}

export async function cancelRun(client: IClientAggregate, runId: string): Promise<void> {
  await client.execute({ operation: "cancel", runId: { value: runId } });
}

export async function downloadOutput(
  client: IClientAggregate,
  runId: string,
): Promise<RenderDownloadVO> {
  const out = await client.execute({ operation: "download_output", runId: { value: runId } });
  return out.download ?? { blob: new Blob([]), filename: "", sizeBytes: 0 };
}

export async function inspectFull(
  client: IClientAggregate,
  path: string,
): Promise<InspectFullVO> {
  const out = await client.execute({ operation: "inspect_full", inputPath: { value: path } });
  return out.inspectFull!;
}

export async function uploadFile(
  client: IClientAggregate,
  file: File,
): Promise<{ path: string }> {
  const out = await client.execute({ operation: "upload_file", file });
  return { path: out.uploadPath?.value ?? "" };
}

export function watchProgress(
  client: IClientAggregate,
  runId: string,
  callbacks: {
    onStatus?: (status: "connecting" | "open" | "closed" | "error") => void;
    onState?: (state: { stage: string; terminal: boolean }) => void;
    onProgress?: (snapshot: ProgressSnapshot) => void;
    onComplete?: (meta: {
      available: boolean;
      video_path: string | null;
      size_bytes: number | null;
      state: string;
    }) => void;
    onError?: (err: Error) => void;
  },
): () => void {
  const unsubPromise = client.execute({
    operation: "watch_progress",
    runId: { value: runId },
    onStatus: callbacks.onStatus,
    onState: callbacks.onState,
    onProgress: callbacks.onProgress,
    onComplete: callbacks.onComplete,
    onError: callbacks.onError,
  });
  return () => {
    void unsubPromise.then((out) => out.unsubscribe?.());
  };
}
