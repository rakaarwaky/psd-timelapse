/**
 * Execute-dispatch and localStorage helpers for the PSD Timelapse AES root layer.
 *
 * Single entry point over IClientAggregate. Centralizes every client
 * aggregate call so smart containers never touch removed direct methods.
 *
 * Also provides localStorage-backed run tracking helpers shared by the
 * queue, studio, and gallery smart containers.
 */

import type {
  InspectFullVO,
  RenderCompletedVO,
  RenderDownloadVO,
} from "./shared/src/client/taxonomy_client_vo.js";
import type { IClientAggregate } from "./shared/src/client/contract_client_aggregate.js";
import type {
  CompletedItem,
  ProgressSnapshot,
} from "./queue/src/surface_queue_component";
import type {
  ActiveRunRecord,
  CompletedRunRecord,
} from "./root_run_container.js";
import { loadCompletedRuns, COMPLETED_KEY } from "./root_run_container.js";

// ---------------------------------------------------------------------------
// Live state helpers — localStorage-backed run tracking
// ---------------------------------------------------------------------------

/** Map a persisted completed-run record into a surface CompletedItem. */
export function completedItemFromStorage(r: CompletedRunRecord): CompletedItem {
  return {
    id: r.id,
    inputPath: "",
    outputPath: r.outputPath ?? undefined,
    sizeBytes: r.sizeBytes ?? undefined,
    durationSeconds: r.durationSeconds ?? 0,
    imageSrc: undefined,
  };
}

/** Serialize a CompletedItem into the persisted storage record. */
export function serializeCompletedItem(c: CompletedItem): CompletedRunRecord {
  return {
    id: c.id,
    outputPath: c.outputPath ?? null,
    sizeBytes: c.sizeBytes ?? null,
    durationSeconds: c.durationSeconds,
  };
}

/** Persist completed runs to localStorage (or the in-memory fallback). */
export function saveCompletedRuns(items: ReadonlyArray<CompletedItem>): void {
  const records = items.map(serializeCompletedItem);
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.setItem(COMPLETED_KEY, JSON.stringify(records));
    }
  } catch (err) {
    console.warn("saveCompletedRuns: failed to persist completed runs", err);
  }
}

/**
 * Merge server-truth completed runs into the localStorage cache.
 *
 * Server items win on duplicates, but only for fields the server actually
 * provides: `listCompletedRuns` carries no `outputPath`/`sizeBytes`, so a
 * server item must never clobber a real local `outputPath` with `undefined`.
 */
export function mergeCompletedRuns(
  prev: ReadonlyArray<CompletedItem>,
  serverItems: ReadonlyArray<CompletedItem>,
): CompletedItem[] {
  const byId = new Map<string, CompletedItem>();
  for (const item of prev) byId.set(item.id, item);
  for (const item of serverItems) {
    const existing = byId.get(item.id);
    if (!existing) {
      byId.set(item.id, item);
      continue;
    }
    byId.set(item.id, {
      ...existing,
      inputPath:
        item.inputPath !== undefined ? item.inputPath : existing.inputPath,
      durationSeconds:
        item.durationSeconds !== undefined && item.durationSeconds !== 0
          ? item.durationSeconds
          : existing.durationSeconds,
      outputPath: item.outputPath ?? existing.outputPath,
      sizeBytes: item.sizeBytes ?? existing.sizeBytes,
      imageSrc: item.imageSrc ?? existing.imageSrc,
    });
  }
  return [...byId.values()];
}

/** Load completed runs from localStorage as surface CompletedItems. */
export function loadCompletedRunsFromStorage(): CompletedItem[] {
  return loadCompletedRuns().map(completedItemFromStorage);
}

/** Trigger a browser download for an in-memory blob. */
export function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Alias for `triggerDownload` matching the PR's `triggerBrowserDownload`
 * import name used by the gallery and smart containers.
 */
export const triggerBrowserDownload = triggerDownload;

// ---------------------------------------------------------------------------
// Execute-dispatch helpers — single entry point over IClientAggregate.
// AES103: centralize every client aggregate call so the smart containers
// never touch removed direct methods (e.g. client.listCompletedRuns).
// ---------------------------------------------------------------------------

export async function listCompletedRuns(
  client: IClientAggregate,
): Promise<RenderCompletedVO[]> {
  const out = await client.execute({ operation: "list_completed_runs" });
  return [...(out.completedRuns ?? [])];
}

/**
 * POST credentials to ``/api/auth/login`` and store the bearer token in
 * sessionStorage so mutating transport calls pick it up on the next request.
 * Throws on 401 (bad credentials) or 400 (login not configured).
 */
class LoginFailedError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "LoginFailedError";
  }
}

export async function login(username: string, password: string): Promise<void> {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) {
    let message = "Login failed";
    try {
      const body = await response.json();
      if (body?.error?.message) message = body.error.message;
    } catch {
      /* keep default message */
    }
    throw new LoginFailedError(message);
  }
  const body = await response.json();
  const token = body?.token;
  if (!token || typeof token !== "string") {
    throw new LoginFailedError("Login succeeded but server returned no token");
  }
  setSessionToken(token);
}

function setSessionToken(token: string): void {
  if (typeof sessionStorage === "undefined") return;
  sessionStorage.setItem("pt_auth_token", token);
}

/** Remove the bearer token from sessionStorage (logout). */
export function clearSessionToken(): void {
  if (typeof sessionStorage === "undefined") return;
  sessionStorage.removeItem("pt_auth_token");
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
      : ((handleRunId as unknown as { value?: string } | undefined)?.value ??
        "");
  return { runId };
}

export async function cancelRun(
  client: IClientAggregate,
  runId: string,
): Promise<void> {
  await client.execute({ operation: "cancel", runId: { value: runId } });
}

export async function downloadOutput(
  client: IClientAggregate,
  runId: string,
): Promise<RenderDownloadVO> {
  const out = await client.execute({
    operation: "download_output",
    runId: { value: runId },
  });
  return out.download ?? { blob: new Blob([]), filename: "", sizeBytes: 0 };
}

export async function inspectFull(
  client: IClientAggregate,
  path: string,
): Promise<InspectFullVO> {
  const out = await client.execute({
    operation: "inspect_full",
    inputPath: { value: path },
  });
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

// ---------------------------------------------------------------------------
// *Aggregate aliases — the PR's smart containers import these names.
// Each delegates to the canonical helper above so both naming conventions
// share one implementation.
// ---------------------------------------------------------------------------

export const listCompletedRunsAggregate = listCompletedRuns;
export const startRenderAggregate = startRender;
export const cancelRunAggregate = cancelRun;
export const downloadOutputAggregate = downloadOutput;
export const inspectFullAggregate = inspectFull;
export const uploadFileAggregate = uploadFile;
export const watchProgressAggregate = watchProgress;

// Re-exported types so smart containers can import them alongside the helpers.
export type { ActiveRunRecord, CompletedRunRecord };
