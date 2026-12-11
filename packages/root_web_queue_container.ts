/**
 * Queue smart container for the PSD Timelapse AES root layer.
 *
 * Wraps QueueSurface with live client-aggregate state, localStorage-backed
 * run persistence, and progress tracking.
 */

import { useState, useEffect, useCallback, createElement } from "react";
import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import {
  type CompletedItem,
  type QueuedItem,
  type RunHandle,
  type ProgressSnapshot,
  QueueSurface,
} from "./queue/src/surface_queue_component";
import {
  loadActiveRun,
  clearActiveRun,
  loadCompletedRuns,
  loadQueuedRuns,
  persistActiveRun,
  persistQueuedRuns,
  COMPLETED_KEY,
} from "./root_run_container.js";
import type {
  ActiveRunRecord,
  CompletedRunRecord,
  QueuedRunRecord,
} from "./root_run_container.js";
import {
  listCompletedRuns,
  cancelRun,
  downloadOutput,
  startRender,
  uploadFile,
  watchProgress,
} from "./root_web_container_entry.js";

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

/** Map persisted queued-run records into surface QueuedItems (position derived). */
function queuedItemsFromRecords(
  records: ReadonlyArray<QueuedRunRecord>,
): QueuedItem[] {
  return records.map((r, index) => ({
    id: r.id,
    inputPath: r.inputPath,
    sizeBytes: r.sizeBytes ?? undefined,
    position: index + 1,
  }));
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
  const [activeRun, setActiveRun] = useState<ActiveRunRecord | null>(() => {
    const stored = loadActiveRun();
    if (!stored) return null;
    // A run already recorded as completed is terminal — Studio owns its
    // mount-time consumption, so the queue must not resurrect it as active.
    if (loadCompletedRuns().some((c) => c.id === stored.runId)) return null;
    return stored;
  });
  const [queued, setQueued] = useState<ReadonlyArray<QueuedItem>>(() =>
    queuedItemsFromRecords(loadQueuedRuns()),
  );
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
    listCompletedRuns(client)
      .then((runs) => {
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
      })
      .catch(() => {
        if (cancelled) return;
      });
    return () => {
      cancelled = true;
    };
  }, [client]);

  // Teardown sequence shared by on-complete and handleCancel: clear the
  // active-run state and progress indicators.
  const resetActiveRun = useCallback(() => {
    setActiveRun(null);
    clearActiveRun();
    setCurrentStage(null);
    setCurrentPercent(0);
  }, []);

  // on-complete variant: clears the React active-run state so the completed
  // card commits and the active row clears, but leaves `pt-active-run` in
  // localStorage intact so Studio can consume the finished run on mount.
  const resetActiveRunState = useCallback(() => {
    setActiveRun(null);
    setCurrentStage(null);
    setCurrentPercent(0);
  }, []);

  // Start the head of the persisted queue when the active slot frees up.
  // Reads loadQueuedRuns() (never the `queued` state) so the closure captured
  // by the watchProgress effect is never stale; recurses past failed heads so
  // the queue cannot deadlock.
  const promoteNextQueued = useCallback((): void => {
    if (!client) return;
    const records = loadQueuedRuns();
    if (records.length === 0) return;
    const [head, ...remaining] = records;
    startRender(client, head.inputPath)
      .then(({ runId }) => {
        persistActiveRun(runId, head.inputPath);
        setActiveRun({ runId, inputPath: head.inputPath });
        setCurrentStage("planning");
        setCurrentPercent(0);
        persistQueuedRuns(remaining);
        setQueued(queuedItemsFromRecords(remaining));
      })
      .catch((err: unknown) => {
        console.error("promoteNextQueued: startRender failed", err);
        persistQueuedRuns(remaining);
        setQueued(queuedItemsFromRecords(remaining));
        promoteNextQueued();
      });
  }, [client]);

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
        // pt-active-run still holds this run's record at completion time
        // (resetActiveRunState below clears only React state), so the input
        // path is available for the completed card even before a server refetch.
        const storedActive = loadActiveRun();
        const item: CompletedItem = {
          id: activeRunId,
          inputPath:
            storedActive?.runId === activeRunId ? storedActive.inputPath : "",
          outputPath: meta.video_path ?? undefined,
          sizeBytes: meta.size_bytes ?? undefined,
          durationSeconds: 0,
          imageSrc: undefined,
        };
        setCompleted((prev) => {
          const next = prev.some((c) => c.id === activeRunId)
            ? prev
            : [...prev, item];
          saveCompletedRuns(next);
          return next;
        });
        resetActiveRunState();
        promoteNextQueued();
      },
      onError: () => {
        setCurrentStage(null);
        setCurrentPercent(0);
      },
    });
    return unsub;
  }, [client, activeRunId, resetActiveRunState, promoteNextQueued]);

  const activeRunHandle: RunHandle | null = activeRun
    ? {
        run_id: activeRun.runId,
        state: currentStage ?? "pending",
        input_path: activeRun.inputPath,
      }
    : null;
  const activeProgress: ProgressSnapshot | null = activeRunId
    ? {
        run_id: activeRunId,
        stage: currentStage ?? "idle",
        current: 0,
        total: 100,
        percent: currentPercent,
        message: "",
      }
    : null;

  function handleCancel(): void {
    if (!client || !activeRunId) return;
    cancelRun(client, activeRunId).finally(() => {
      resetActiveRun();
    });
  }

  function handleAddPsd(file: File): void {
    // Empty-path guard: reject a missing file or a non-.psd name before any
    // upload, leaving `queued`/`activeRun` untouched.
    if (!file || !file.name.endsWith(".psd")) return;
    if (!client) return;
    const busy = activeRun !== null;
    if (busy) {
      uploadFile(client, file)
        .then(({ path }) => {
          if (!path) {
            console.error("handleAddPsd: empty upload path", file.name);
            return;
          }
          const record: QueuedRunRecord = {
            id: crypto.randomUUID(),
            inputPath: path,
            sizeBytes: file.size,
          };
          const next = [...loadQueuedRuns(), record];
          persistQueuedRuns(next);
          setQueued(queuedItemsFromRecords(next));
        })
        .catch((err: unknown) => {
          console.error("handleAddPsd: upload failed", err);
        });
      return;
    }
    uploadFile(client, file)
      .then(({ path }) => {
        if (!path) {
          console.error("handleAddPsd: empty upload path", file.name);
          return;
        }
        return startRender(client, path).then(({ runId }) => {
          persistActiveRun(runId, path);
          setActiveRun({ runId, inputPath: path });
          setCurrentStage("planning");
          setCurrentPercent(0);
        });
      })
      .catch((err: unknown) => {
        console.error("handleAddPsd: upload/start failed", err);
      });
  }

  function handleRemoveQueued(id: string): void {
    const remaining = loadQueuedRuns().filter((r) => r.id !== id);
    persistQueuedRuns(remaining);
    setQueued(queuedItemsFromRecords(remaining));
  }

  function handleViewInGallery(itemId: string): void {
    try {
      sessionStorage.setItem("gallery:selectedRunId", itemId);
    } catch (err) {
      console.warn(
        "handleViewInGallery: failed to persist selected run id",
        err,
      );
    }
    window.location.hash = "#gallery";
  }

  const handleDownload = useCallback(
    (itemId: string) => {
      if (!client) return;
      downloadOutput(client, itemId)
        .then(({ blob, filename }) => {
          triggerDownload(blob, filename);
        })
        .catch((err: unknown) => {
          console.error("download failed", err);
        });
    },
    [client],
  );

  return createElement(QueueSurface, {
    active: { run: activeRunHandle, progress: activeProgress },
    queued,
    completed,
    onPause: handleCancel,
    onCancel: handleCancel,
    onDownload: handleDownload,
    onAddPsd: handleAddPsd,
    onRemoveQueued: handleRemoveQueued,
    onViewInGallery: handleViewInGallery,
  });
}
