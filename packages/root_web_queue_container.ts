/**
 * Queue smart container for the PSD Timelapse AES root layer.
 *
 * Wraps QueueSurface with live client-aggregate state, localStorage-backed
 * run persistence, and progress tracking.
 */

import {
  useState,
  useEffect,
  useCallback,
  createElement,
} from "react";
import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import {
  type CompletedItem,
  type RunHandle,
  type ProgressSnapshot,
  QueueSurface,
} from "./queue/src/surface_queue_component";
import type { IClientAggregate } from "./shared/src/client/contract_client_aggregate.js";
import {
  loadActiveRun,
  clearActiveRun,
  loadCompletedRuns,
  COMPLETED_KEY,
} from "./root_run_container.js";
import type {
  ActiveRunRecord,
  CompletedRunRecord,
} from "./root_run_container.js";
import { listCompletedRuns, cancelRun, downloadOutput, watchProgress } from "./root_web_container_entry.js";

// ---------------------------------------------------------------------------
// Live state helpers — localStorage-backed run tracking
// ---------------------------------------------------------------------------

/** Map a persisted completed-run record into a surface CompletedItem. */
export function completedItemFromStorage(
  r: CompletedRunRecord,
): CompletedItem {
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

/** Merge server-truth completed runs into the localStorage cache. */
export function mergeCompletedRuns(
  prev: ReadonlyArray<CompletedItem>,
  serverItems: ReadonlyArray<CompletedItem>,
): CompletedItem[] {
  const byId = new Map<string, CompletedItem>();
  for (const item of prev) byId.set(item.id, item);
  for (const item of serverItems) byId.set(item.id, item);
  return [...byId.values()];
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
  URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------------------
// Smart container
// ---------------------------------------------------------------------------

/**
 * QueueContainer wraps QueueSurface with live client aggregate state.
 * Tracks active renders via watchProgress, persists completed runs locally,
 * and maps aggregate VOs into the passive QueueSurface prop contract.
 */
export function QueueContainer() {
  const client = useOptionalClient();
  const [activeRun, setActiveRun] = useState<ActiveRunRecord | null>(() => loadActiveRun());
  const [completed, setCompleted] = useState<ReadonlyArray<CompletedItem>>(() =>
    loadCompletedRuns().map(completedItemFromStorage),
  );
  const [currentStage, setCurrentStage] = useState<string | null>(null);
  const [currentPercent, setCurrentPercent] = useState<number>(0);

  const activeRunId = activeRun?.runId ?? null;

  // Supplement localStorage cache with server-truth completed runs.
  useEffect(() => {
    if (!client) return;
    let cancelled = false;
    listCompletedRuns(client).then((runs) => {
      if (cancelled) return;
      const serverItems: CompletedItem[] = runs.map((r) => ({
        id: r.runId,
        inputPath: r.inputPath,
        outputPath: undefined,
        sizeBytes: undefined,
        durationSeconds: r.durationSeconds ?? 0,
        imageSrc: undefined,
      }));
      setCompleted((prev) => {
        const merged = mergeCompletedRuns(prev, serverItems);
        saveCompletedRuns(merged);
        return merged;
      });
    }).catch(() => {
      if (cancelled) return;
    });
    return () => { cancelled = true; };
  }, [client]);

  // Teardown sequence shared by on-complete and handleCancel: clear the
  // active-run state and progress indicators.
  const resetActiveRun = useCallback(() => {
    setActiveRun(null);
    clearActiveRun();
    setCurrentStage(null);
    setCurrentPercent(0);
  }, []);

  useEffect(() => {
    if (!client || !activeRunId) return;
    const unsub = watchProgress(client, activeRunId, {
      onStatus: () => {},
      onState: (stageObj) => setCurrentStage(stageObj.stage),
      onProgress: (snapshot) => {
        setCurrentStage(snapshot.stage);
        setCurrentPercent(snapshot.percent);
      },
      onComplete: (meta) => {
        const item: CompletedItem = {
          id: activeRunId,
          inputPath: "",
          outputPath: undefined,
          sizeBytes: meta.size_bytes ?? undefined,
          durationSeconds: 0,
          imageSrc: undefined,
        };
        setCompleted((prev) => {
          const next = prev.some((c) => c.id === activeRunId) ? prev : [...prev, item];
          saveCompletedRuns(next);
          return next;
        });
        resetActiveRun();
      },
      onError: () => {
        setCurrentStage(null);
        setCurrentPercent(0);
      },
    });
    return unsub;
  }, [client, activeRunId, resetActiveRun]);

  const activeRunHandle: RunHandle | null = activeRun
    ? {
        run_id: activeRun.runId,
        state: currentStage ?? "pending",
        input_path: activeRun.inputPath,
      }
    : null;
  const activeProgress: ProgressSnapshot | null = activeRunId
    ? { run_id: activeRunId, stage: currentStage ?? "idle", current: 0, total: 100, percent: currentPercent, message: "" }
    : null;

  function handleCancel(): void {
    if (!client || !activeRunId) return;
    cancelRun(client, activeRunId).finally(() => {
      resetActiveRun();
    });
  }

  const handleDownload = useCallback((itemId: string) => {
    if (!client) return;
    downloadOutput(client, itemId).then(({ blob, filename }) => {
      triggerDownload(blob, filename);
    }).catch((err: unknown) => {
      console.error("download failed", err);
    });
  }, [client]);

  return createElement(QueueSurface, {
    active: { run: activeRunHandle, progress: activeProgress },
    queued: [],
    completed,
    onPause: handleCancel,
    onCancel: handleCancel,
    onDownload: handleDownload,
  });
}
