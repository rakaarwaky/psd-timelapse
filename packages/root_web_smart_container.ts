/**
 * Smart containers (AES root layer).
 *
 * QueueContainer, StudioContainer, GalleryContainer — each wraps a passive
 * surface with live client-aggregate state, localStorage-backed run
 * persistence, and browser download mechanics.
 *
 * Extracted from root_web_main_entry.ts to keep both files under the AES301
 * file-size limit while preserving the AES102 suffix convention
 * (`*_container`).
 */

import {
  useState,
  useEffect,
  useCallback,
  useMemo,
  useRef,
  createElement,
} from "react";
import type { ChangeEvent, KeyboardEvent } from "react";

import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import {
  type CompletedItem,
  type RunHandle,
  type ProgressSnapshot,
  QueueSurface,
} from "./queue/src/surface_queue_component";
import {
  GallerySurface,
  type GalleryFeatured,
  type GalleryItem,
} from "./gallery/src/surface_gallery_component";
import {
  StudioLanding,
  type StudioLayerRow,
  type StudioFileMeta,
} from "./studio/src/surface_studio_landing_component";
import type { InspectFullVO } from "./shared/src/client/taxonomy_client_vo.js";
import type {
  RenderCompletedVO,
  RenderDownloadVO,
} from "./shared/src/client/taxonomy_client_vo.js";
import type { IClientAggregate } from "./shared/src/client/contract_client_aggregate.js";
import { createPsdAggregate } from "./psd/src/root_psd_container.js";
import { parsePsdFile } from "./shared/src/psd/utility_psd_parser.js";
import type {
  IPsdAggregate,
  PsdDocumentVO,
  LayerVO,
} from "./shared/src/psd/index.js";
import {
  loadActiveRun,
  clearActiveRun,
  persistActiveRun,
  loadCompletedRuns,
  COMPLETED_KEY,
} from "./root_run_container.js";
import type {
  ActiveRunRecord,
  CompletedRunRecord,
} from "./root_run_container.js";

// ---------------------------------------------------------------------------
// Live state helpers — localStorage-backed run tracking
// ---------------------------------------------------------------------------

// persistActiveRun / loadActiveRun / clearActiveRun / loadCompletedRuns are
// imported from root_run_container.ts so the persistence contract is tested
// against the real implementation.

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

/**
 * Merge server-truth completed runs into the localStorage cache.
 *
 * - Server data is authoritative: for runs present in both lists the server
 *   version replaces the local one, preferring server metadata
 *   (`durationSeconds`, `inputPath`).
 * - `outputPath` is intentionally `undefined` for server-truth items: the
 *   download handler keys off `item.id`, so the field is dead data for them
 *   and the Download button stays disabled until a session-local render
 *   supplies a real output identifier.
 */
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
// Execute-dispatch helpers — single entry point over IClientAggregate.
// AES103: centralize every client aggregate call so the smart containers
// never touch removed direct methods (e.g. client.listCompletedRuns).
// ---------------------------------------------------------------------------

async function listCompletedRuns(
  client: IClientAggregate,
): Promise<RenderCompletedVO[]> {
  const out = await client.execute({ operation: "list_completed_runs" });
  return [...(out.completedRuns ?? [])];
}

async function startRender(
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

async function cancelRun(client: IClientAggregate, runId: string): Promise<void> {
  await client.execute({ operation: "cancel", runId: { value: runId } });
}

async function downloadOutput(
  client: IClientAggregate,
  runId: string,
): Promise<RenderDownloadVO> {
  const out = await client.execute({ operation: "download_output", runId: { value: runId } });
  return out.download ?? { blob: new Blob([]), filename: "", sizeBytes: 0 };
}

async function inspectFull(client: IClientAggregate, path: string): Promise<InspectFullVO> {
  const out = await client.execute({ operation: "inspect_full", inputPath: { value: path } });
  return out.inspectFull!;
}

async function uploadFile(
  client: IClientAggregate,
  file: File,
): Promise<{ path: string }> {
  const out = await client.execute({ operation: "upload_file", file });
  return { path: out.uploadPath?.value ?? "" };
}

function watchProgress(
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
// Smart containers
// ---------------------------------------------------------------------------

/**
 * QueueContainer wraps QueueSurface with live client aggregate state.
 * Tracks active renders via watchProgress, persists completed runs locally,
 * and maps aggregate VOs into the passive QueueSurface prop contract.
 *
 * Reads `loadActiveRun()` on mount so a run persisted by `persistActiveRun`
 * (called from StudioContainer.handleRender) appears on the Queue page after
 * navigating to `#queue`.
 */
export function QueueContainer() {
  const client = useOptionalClient();
  const [activeRun, setActiveRun] = useState<ActiveRunRecord | null>(() => loadActiveRun());
  const [completed, setCompleted] = useState<ReadonlyArray<CompletedItem>>(() =>
    loadCompletedRuns().map(completedItemFromStorage)
  );
  const [currentStage, setCurrentStage] = useState<string | null>(null);
  const [currentPercent, setCurrentPercent] = useState<number>(0);

  const activeRunId = activeRun?.runId ?? null;

  // Supplement localStorage cache with server-truth completed runs.
  // outputPath is intentionally undefined here: the download handler keys
  // off item.id, so the field is dead data for server-truth items and the
  // Download button stays disabled until a session-local render supplies a
  // real output identifier.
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
      // server unavailable; keep localStorage cache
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
      onStatus: () => {}, // status — not surfaced directly
      onState: (stageObj) => setCurrentStage(stageObj.stage),
      onProgress: (snapshot) => {
        setCurrentStage(snapshot.stage);
        setCurrentPercent(snapshot.percent);
      },
      onComplete: (meta) => {
        const item: CompletedItem = {
          id: activeRunId,
          inputPath: "",
          // Server file path, not a browser download identifier — the
          // download handler uses item.id, so this stays undefined.
          outputPath: undefined,
          sizeBytes: meta.size_bytes ?? undefined,
          // RenderOutputMetaVO carries no duration; the server-truth merge
          // effect backfills it on the next listCompletedRuns refresh.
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

interface InspectState {
  readonly status: "idle" | "loading" | "error" | "ready";
  readonly doc?: InspectFullVO;
  readonly error?: Error;
}

export interface StudioContainerProps {
  readonly psdAggregate?: IPsdAggregate;
}

/**
 * StudioContainer (smart container):
 * Owns `selectedFile`, `psdDoc`, `inspectState`, `serverPath` (editable
 * text field, labelled "server path (optional, for manual inspect)").
 * Drives `client.inspectFull(serverPath)` on manual re-inspect,
 * maps client-side `psdDoc` layers into passive `StudioLanding` props,
 * and on RENDER uploads the picked file (if any) before calling
 * `startRender(serverPath)`.
 */
export function StudioContainer({ psdAggregate: injectedPsd }: StudioContainerProps = {}) {
  const client = useOptionalClient();
  const psdAggregate = useMemo(
    () => injectedPsd ?? createPsdAggregate(),
    [injectedPsd],
  );
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [psdDoc, setPsdDoc] = useState<PsdDocumentVO | null>(null);
  // Prefill the server-path field from the persisted active run's inputPath
  // so re-entering Studio after navigating to #queue resumes the path.
  const [serverPath, setServerPath] = useState<string>(() => {
    const stored = loadActiveRun();
    return stored?.inputPath ?? "";
  });
  const [inspectState, setInspectState] = useState<InspectState>({
    status: "idle",
  });
  // Tracks client-side layer edits (remove / rearrange) applied to a
  // server-inspected document. Kept separate from `inspectState.doc` so the
  // original inspect payload stays intact while edits accumulate. Cleared
  // whenever a new inspect/pick replaces the source document.
  const [editedInspectDoc, setEditedInspectDoc] =
    useState<PsdDocumentVO | null>(null);
  const [activeLayerId, setActiveLayerId] = useState<string | null>(null);

  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [currentStage, setCurrentStage] = useState<string>("idle");
  const [currentPercent, setCurrentPercent] = useState<number>(0);

  useEffect(() => {
    if (!client || !activeRunId) return;
    // Only subscribe to progress while the Studio page is the active route.
    if (window.location.hash.slice(1) !== "studio") return;
    const unsub = watchProgress(client, activeRunId, {
      onStatus: () => {},
      onState: (stageObj) => setCurrentStage(stageObj.stage),
      onProgress: (snapshot) => {
        setCurrentStage(snapshot.stage);
        setCurrentPercent(snapshot.percent);
      },
      onComplete: () => {
        setCurrentStage("completed");
        setCurrentPercent(100);
      },
      onError: () => {
        setCurrentStage("failed");
      },
    });
    return unsub;
  }, [client, activeRunId]);

  function executeInspect(path: string) {
    if (!client) {
      setInspectState({
        status: "error",
        error: new Error("Server client not available"),
      });
      return;
    }
    const target = path.trim();
    if (!target) {
      setInspectState({
        status: "error",
        error: new Error("Server path cannot be empty"),
      });
      return;
    }
    setInspectState({ status: "loading" });
    inspectFull(client, target)
      .then((doc) => {
        setEditedInspectDoc(null);
        setActiveLayerId(doc.layers[0]?.name ? "layer-0" : null);
        setInspectState({ status: "ready", doc });
      })
      .catch((err: unknown) => {
        setInspectState({
          status: "error",
          error: err instanceof Error ? err : new Error(String(err)),
        });
      });
  }

  function handlePickFile(file: File) {
    setSelectedFile(file);
    setPsdDoc(null);
    setEditedInspectDoc(null);
    setActiveLayerId(null);
    if (!psdAggregate) {
      setInspectState({
        status: "error",
        error: new Error("PSD aggregate not available"),
      });
      return;
    }
    setInspectState({ status: "loading" });
    psdAggregate
      .execute({ operation: "validate", file })
      .then((out) => {
        if (!out.validation?.valid) {
          setInspectState({
            status: "error",
            error: new Error(
              out.validation?.errors?.join("; ") || "Invalid PSD file",
            ),
          });
          return;
        }
        return parsePsdFile(file).then((doc) => {
          // Issue #307: a document with zero layers is a corrupt/invalid
          // PSD (missing layer and mask info section); surface the error
          // instead of showing an empty layer panel.
          if (doc.layerCount === 0) {
            setInspectState({
              status: "error",
              error: new Error(
                `Invalid PSD file: no layers found in ${file.name} (missing or empty layer and mask info section)`,
              ),
            });
            return;
          }
          setPsdDoc(doc);
          setActiveLayerId(doc.layers[0]?.id ?? null);
          setInspectState({ status: "ready" });
        });
      })
      .catch((err: unknown) => {
        setInspectState({
          status: "error",
          error: err instanceof Error ? err : new Error(String(err)),
        });
      });
  }

  function handleReinspect() {
    if (serverPath.trim()) {
      executeInspect(serverPath);
    }
  }

  async function handleRender(_settings: { quality: string; resolution: string }) {
    if (!client) {
      setInspectState({
        status: "error",
        error: new Error("Server client not available"),
      });
      return;
    }
    let pathToRender = "";
    if (selectedFile) {
      try {
        const uploaded = await uploadFile(client, selectedFile);
        pathToRender = uploaded.path;
        if (!pathToRender) {
          setInspectState({
            status: "error",
            error: new Error("Upload succeeded but server returned no path"),
          });
          return;
        }
        setServerPath(pathToRender);
      } catch (err: unknown) {
        setInspectState({
          status: "error",
          error: err instanceof Error ? err : new Error(String(err)),
        });
        return;
      }
    } else {
      pathToRender = serverPath.trim();
      if (!pathToRender) {
        setInspectState({
          status: "error",
          error: new Error(
            "Pick a PSD file or enter a server path before rendering",
          ),
        });
        return;
      }
    }
    try {
      const { runId } = await startRender(client, pathToRender);
      persistActiveRun(runId, pathToRender);
      setActiveRunId(runId);
      setCurrentStage("planning");
      setCurrentPercent(0);
      window.location.hash = "#queue";
    } catch (err: unknown) {
      setInspectState({
        status: "error",
        error: err instanceof Error ? err : new Error(String(err)),
      });
    }
  }

  const layers: readonly StudioLayerRow[] | undefined = useMemo(() => {
    if (psdDoc) {
      return psdDoc.layers.map((layer: LayerVO) => ({
        id: layer.id,
        label: layer.name,
        visible: layer.visible,
        classification: layer.classification ?? "",
      }));
    }
    if (editedInspectDoc) {
      return editedInspectDoc.layers.map((layer: LayerVO) => ({
        id: layer.id,
        label: layer.name,
        visible: layer.visible,
        classification: layer.classification ?? "",
      }));
    }
    if (inspectState.doc) {
      return inspectState.doc.layers.map((layer, index) => ({
        id: `layer-${index}`,
        label: layer.name,
        visible: layer.visible,
        classification: layer.classification,
      }));
    }
    return undefined;
  }, [psdDoc, editedInspectDoc, inspectState.doc]);

  // Builds an in-memory PsdDocumentVO from the inspect payload if not yet converted
  const resolveCurrentDoc = useCallback((): PsdDocumentVO | null => {
    if (psdDoc) return psdDoc;
    if (editedInspectDoc) return editedInspectDoc;
    if (inspectState.doc) {
      const inspectLayers: LayerVO[] = inspectState.doc.layers.map((l, index) => ({
        id: `layer-${index}`,
        name: l.name,
        visible: l.visible,
        bounds: l.bounds,
        classification: l.classification,
      }));
      return {
        width: inspectState.doc.width,
        height: inspectState.doc.height,
        layerCount: inspectLayers.length,
        layers: inspectLayers,
      };
    }
    return null;
  }, [psdDoc, editedInspectDoc, inspectState.doc]);

  const handleSelectLayer = useCallback((layerId: string) => {
    setActiveLayerId(layerId);
  }, []);

  const handleRemoveLayer = useCallback(async (layerId: string) => {
    const currentDoc = resolveCurrentDoc();
    if (!currentDoc) return;
    try {
      const out = await psdAggregate.execute({
        operation: "remove_layer",
        document: currentDoc,
        layerId,
      });
      if (out.document) {
        if (psdDoc) {
          setPsdDoc(out.document);
        } else {
          setEditedInspectDoc(out.document);
        }
        setActiveLayerId((prev) => {
          if (prev === layerId) {
            return out.document?.layers[0]?.id ?? null;
          }
          return prev;
        });
      }
    } catch (err: unknown) {
      console.error("remove_layer failed", err);
    }
  }, [resolveCurrentDoc, psdAggregate, psdDoc]);

  const handleRearrangeLayers = useCallback(async (fromIndex: number, toIndex: number) => {
    const currentDoc = resolveCurrentDoc();
    if (!currentDoc) return;
    try {
      const out = await psdAggregate.execute({
        operation: "rearrange_layers",
        document: currentDoc,
        fromIndex,
        toIndex,
      });
      if (out.document) {
        if (psdDoc) {
          setPsdDoc(out.document);
        } else {
          setEditedInspectDoc(out.document);
        }
      }
    } catch (err: unknown) {
      console.error("rearrange_layers failed", err);
    }
  }, [resolveCurrentDoc, psdAggregate, psdDoc]);

  const fileMeta: StudioFileMeta | undefined = useMemo(() => {
    if (psdDoc) {
      const name = psdDoc.sourceFile?.name ?? selectedFile?.name ?? "document.psd";
      const sizeBytes = psdDoc.sourceFile?.sizeBytes ?? selectedFile?.size ?? 0;
      const sizeLabel = sizeBytes > 0
        ? `${(sizeBytes / (1024 * 1024)).toFixed(1)} MB`
        : "";
      const dims = psdDoc.width > 0 && psdDoc.height > 0
        ? `${psdDoc.width} × ${psdDoc.height}`
        : "";
      return {
        name,
        sizeLabel,
        dimensions: dims,
        layerCount: psdDoc.layerCount,
      };
    }
    if (inspectState.doc) {
      return {
        name:
          selectedFile?.name ??
          serverPath.split(/[/\\]/).filter(Boolean).pop() ??
          "document.psd",
        sizeLabel: selectedFile
          ? `${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB`
          : "",
        dimensions: `${inspectState.doc.width} × ${inspectState.doc.height}`,
        layerCount: editedInspectDoc?.layerCount ?? inspectState.doc.layer_count,
      };
    }
    if (selectedFile) {
      return {
        name: selectedFile.name,
        sizeLabel: `${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB`,
      };
    }
    return undefined;
  }, [psdDoc, inspectState.doc, selectedFile, serverPath]);

  const progress = useMemo(
    () => (activeRunId ? { percent: currentPercent, stage: currentStage } : null),
    [activeRunId, currentPercent, currentStage],
  );

  return createElement(
    "div",
    {
      className: "pt-studio-container",
      style: {
        display: "flex",
        flexDirection: "column",
        flex: 1,
        minHeight: 0,
        width: "100%",
      },
    },
    createElement(
      "div",
      {
        className: "pt-studio-server-path-bar",
        "data-testid": "studio-server-path-bar",
        style: {
          display: "flex",
          alignItems: "center",
          gap: "12px",
          padding: "8px 20px",
          background: "rgba(10, 14, 23, 0.95)",
          borderBottom: "1px solid rgba(255, 255, 255, 0.08)",
          fontSize: "12px",
          zIndex: 2,
        },
      },
      createElement(
        "label",
        {
          htmlFor: "pt-studio-server-path-input",
          title:
            "Type or paste the full absolute path to a PSD already on the server. Only needed if you did not pick a file from your computer.",
          style: {
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            color: "var(--pt-muted, #8b919d)",
            fontWeight: 500,
            whiteSpace: "nowrap",
            cursor: "help",
          },
        },
        createElement(
          "span",
          { className: "material-symbols-outlined", style: { fontSize: "16px" } },
          "dns",
        ),
        "server path (optional, for manual inspect):",
      ),
      createElement("input", {
        id: "pt-studio-server-path-input",
        "data-testid": "studio-server-path-input",
        type: "text",
        "aria-label": "server path (optional, for manual inspect)",
        title: "Type or paste the full absolute path to the PSD on the server",
        value: serverPath,
        onChange: (e: ChangeEvent<HTMLInputElement>) =>
          setServerPath(e.target.value),
        onKeyDown: (e: KeyboardEvent<HTMLInputElement>) => {
          if (e.key === "Enter") handleReinspect();
        },
        placeholder: "/absolute/path/to/design.psd",
        style: {
          flex: 1,
          background: "rgba(255, 255, 255, 0.05)",
          border: "1px solid rgba(255, 255, 255, 0.15)",
          borderRadius: "4px",
          padding: "4px 10px",
          color: "#ffffff",
          fontFamily: "var(--pt-font-mono, monospace)",
          fontSize: "12px",
          outline: "none",
        },
      }),
      createElement(
        "button",
        {
          type: "button",
          "data-testid": "studio-server-path-inspect-btn",
          onClick: handleReinspect,
          disabled: inspectState.status === "loading" || !serverPath.trim(),
          style: {
            padding: "4px 12px",
            borderRadius: "4px",
            background: "var(--pt-primary, #6366f1)",
            color: "#ffffff",
            border: "none",
            fontSize: "12px",
            fontWeight: 500,
            cursor:
              inspectState.status === "loading" || !serverPath.trim()
                ? "not-allowed"
                : "pointer",
            opacity:
              inspectState.status === "loading" || !serverPath.trim() ? 0.6 : 1,
          },
        },
        inspectState.status === "loading" ? "Inspecting..." : "Inspect",
      ),
      inspectState.status === "error" && inspectState.error
        ? createElement(
            "span",
            {
              "data-testid": "studio-server-path-error",
              style: { color: "#ef4444", fontSize: "11px" },
            },
            inspectState.error.message,
          )
        : null,
      inspectState.status === "ready"
        ? createElement(
            "span",
            {
              "data-testid": "studio-server-path-ready",
              style: {
                color: "#10b981",
                fontSize: "11px",
                display: "inline-flex",
                alignItems: "center",
                gap: "4px",
              },
            },
            createElement(
              "span",
              {
                className: "material-symbols-outlined",
                style: { fontSize: "14px" },
              },
              "check",
            ),
            "Inspected",
          )
        : null,
    ),
    createElement(StudioLanding, {
      onPickFile: handlePickFile,
      onReinspect: handleReinspect,
      onRender: handleRender,
      onSelectLayer: handleSelectLayer,
      onRemoveLayer: handleRemoveLayer,
      onRearrangeLayers: handleRearrangeLayers,
      layers,
      activeLayerId: activeLayerId ?? undefined,
      fileMeta,
      runId: activeRunId,
      progress,
    }),
  );
}

// ---------------------------------------------------------------------------
// Browser download helper
// ---------------------------------------------------------------------------

function triggerBrowserDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------------------------------------------------------------------------
// Gallery smart container
// ---------------------------------------------------------------------------

/**
 * GalleryContainer wraps GallerySurface with live client data.
 * Fetches completed runs via `listCompletedRuns`, resolves video
 * object-URLs lazily on play via `downloadOutput`, and revokes on close.
 */
export function GalleryContainer() {
  const client = useOptionalClient();
  const [state, setState] = useState<{
    status: "loading" | "ready" | "error";
    items: GalleryItem[];
    featured?: GalleryFeatured;
  }>({ status: "loading", items: [] });

  const load = useCallback(async () => {
    if (!client) {
      setState({ status: "ready", items: [] });
      return;
    }
    try {
      const runs = await listCompletedRuns(client);
      const mapped: GalleryItem[] = runs.map((r) => {
        const stem = r.inputPath.split("/").pop()?.replace(/\.psd$/i, "") ?? r.runId;
        return {
          id: r.runId,
          title: stem,
          duration: r.durationSeconds != null ? `${r.durationSeconds}s` : "—",
          meta: r.state,
        };
      });
      const featured: GalleryFeatured | undefined = mapped[0]
        ? {
            ...mapped[0],
            path: runs[0].inputPath,
            badges: [runs[0].state],
            chips: [],
          }
        : undefined;
      setState({ status: "ready", items: mapped, featured });
    } catch {
      setState({ status: "error", items: [] });
    }
  }, [client]);

  useEffect(() => {
    void load();
  }, [load]);

  const urlsRef = useRef<Map<string, string>>(new Map());
  const pendingRef = useRef<Set<string>>(new Set());

  const handlePlay = useCallback(
    async (id: string) => {
      if (!client) return;
      if (urlsRef.current.has(id) || pendingRef.current.has(id)) return;
      pendingRef.current.add(id);
      try {
        const { blob } = await downloadOutput(client, id);
        const url = URL.createObjectURL(blob);
        let evictedId: string | undefined;
        // Bound to 2 concurrent object-URLs; evict oldest when exceeded.
        if (urlsRef.current.size >= 2) {
          const oldest = urlsRef.current.keys().next().value!;
          URL.revokeObjectURL(urlsRef.current.get(oldest)!);
          urlsRef.current.delete(oldest);
          evictedId = oldest;
        }
        urlsRef.current.set(id, url);

        setState((prev) => {
          const items = prev.items.map((item) => {
            if (item.id === id) return { ...item, videoUrl: url };
            if (evictedId && item.id === evictedId) return { ...item, videoUrl: undefined };
            return item;
          });
          let featured = prev.featured;
          if (featured) {
            if (featured.id === id) {
              featured = { ...featured, videoUrl: url };
            } else if (evictedId && featured.id === evictedId) {
              featured = { ...featured, videoUrl: undefined };
            }
          }
          return { ...prev, items, featured };
        });
      } catch {
        // download failed; modal shows placeholder
      } finally {
        pendingRef.current.delete(id);
      }
    },
    [client],
  );

  const handleClose = useCallback(() => {
    urlsRef.current.forEach((url: string) => URL.revokeObjectURL(url));
    urlsRef.current.clear();
    setState((prev) => ({
      ...prev,
      items: prev.items.map((item) =>
        item.videoUrl ? { ...item, videoUrl: undefined } : item,
      ),
      featured: prev.featured?.videoUrl
        ? { ...prev.featured, videoUrl: undefined }
        : prev.featured,
    }));
  }, []);

  // Revoke all active object-URLs on unmount
  useEffect(() => {
    return () => {
      urlsRef.current.forEach((url: string) => URL.revokeObjectURL(url));
      urlsRef.current.clear();
    };
  }, []);

  const handleDownload = useCallback(
    async (id: string) => {
      if (!client) return;
      const { blob, filename } = await downloadOutput(client, id);
      triggerBrowserDownload(blob, filename);
    },
    [client],
  );

  const recentItems = state.featured
    ? state.items.filter((item) => item.id !== state.featured!.id)
    : state.items;

  return createElement(GallerySurface, {
    featured: state.featured ?? null,
    recent: recentItems,
    completedCount: state.items.length,
    loading: state.status === "loading",
    onPlay: (id: string) => void handlePlay(id),
    onDownload: (id: string) => void handleDownload(id),
    onRefresh: () => void load(),
    onClose: handleClose,
  });
}
