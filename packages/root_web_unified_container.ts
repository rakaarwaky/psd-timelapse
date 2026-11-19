/**
 * Unified smart container (AES root layer).
 *
 * UnifiedContainer wraps UnifiedSurface with live client-aggregate state.
 * Composes Studio (canvas + layers), Queue (active + queued + completed),
 * and Gallery (featured + recent) into one compact no-scroll viewport.
 *
 * Extracted from root_web_smart_container.ts to keep it under the AES301
 * 1000-line file-size limit.
 */

import {
  useState,
  useEffect,
  useCallback,
  useMemo,
  useRef,
  createElement,
} from "react";

import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import type {
  CompletedItem,
  RunHandle,
  ProgressSnapshot,
} from "./queue/src/surface_queue_component";
import type {
  GalleryFeatured,
  GalleryItem,
} from "./gallery/src/surface_gallery_component";
import type {
  StudioLayerRow,
  StudioFileMeta,
} from "./studio/src/surface_studio_layer_panel_component";
import type { InspectFullVO } from "./shared/src/client/taxonomy_client_vo.js";
import {
  loadActiveRun,
  clearActiveRun,
  persistActiveRun,
  loadCompletedRuns,
} from "./root_run_container.js";
import type {
  ActiveRunRecord,
} from "./root_run_container.js";
import {
  completedItemFromStorage,
  mergeCompletedRuns,
  saveCompletedRuns,
  triggerDownload,
} from "./root_web_smart_container.js";
import { UnifiedSurface } from "./unified/src/surface_unified_component";

// ---------------------------------------------------------------------------
// Browser download helper (for gallery downloads)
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

/**
 * UnifiedContainer wraps UnifiedSurface with live client-aggregate state.
 * Composes Studio (canvas + layers), Queue (active + queued + completed),
 * and Gallery (featured + recent) into one compact no-scroll viewport.
 */
export function UnifiedContainer() {
  const client = useOptionalClient();

  // Studio state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [serverPath, setServerPath] = useState<string>(() => {
    const stored = loadActiveRun();
    return stored?.inputPath ?? "";
  });
  const [inspectState, setInspectState] = useState<{
    status: "idle" | "loading" | "error" | "ready";
    doc?: InspectFullVO;
    error?: Error;
  }>({ status: "idle" });

  const [studioRunId, setStudioRunId] = useState<string | null>(null);
  const [studioStage, setStudioStage] = useState<string>("idle");
  const [studioPercent, setStudioPercent] = useState<number>(0);

  // Queue state
  const [activeRun, setActiveRun] = useState<ActiveRunRecord | null>(() => loadActiveRun());
  const [completed, setCompleted] = useState<ReadonlyArray<CompletedItem>>(() =>
    loadCompletedRuns().map(completedItemFromStorage)
  );
  const [currentStage, setCurrentStage] = useState<string | null>(null);
  const [currentPercent, setCurrentPercent] = useState<number>(0);

  // Gallery state
  const [galleryState, setGalleryState] = useState<{
    status: "loading" | "ready" | "error";
    items: GalleryItem[];
    featured?: GalleryFeatured;
  }>({ status: "loading", items: [], featured: undefined });

  const activeRunId = activeRun?.runId ?? null;

  // Gallery: fetch completed runs on mount
  const loadGallery = useCallback(async () => {
    if (!client) {
      setGalleryState({ status: "ready", items: [] });
      return;
    }
    try {
      const runs = await client.listCompletedRuns();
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
      setGalleryState({ status: "ready", items: mapped, featured });
    } catch {
      setGalleryState({ status: "error", items: [] });
    }
  }, [client]);

  useEffect(() => {
    void loadGallery();
  }, [loadGallery]);

  // Supplement localStorage cache with server-truth completed runs.
  useEffect(() => {
    if (!client) return;
    let cancelled = false;
    client.listCompletedRuns().then((runs) => {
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

  // Teardown sequence
  const resetActiveRun = useCallback(() => {
    setActiveRun(null);
    clearActiveRun();
    setCurrentStage(null);
    setCurrentPercent(0);
  }, []);

  // Watch active run progress
  useEffect(() => {
    if (!client || !activeRunId) return;
    const unsub = client.watchProgress(
      activeRunId,
      () => {},
      (stageObj) => setCurrentStage(stageObj.stage),
      (snapshot) => {
        setCurrentStage(snapshot.stage);
        setCurrentPercent(snapshot.percent);
      },
      (meta) => {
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
      () => {
        setCurrentStage(null);
        setCurrentPercent(0);
      },
    );
    return unsub;
  }, [client, activeRunId, resetActiveRun]);

  // Studio: watch progress
  useEffect(() => {
    if (!client || !studioRunId) return;
    const unsub = client.watchProgress(
      studioRunId,
      () => {},
      (stageObj) => setStudioStage(stageObj.stage),
      (snapshot) => {
        setStudioStage(snapshot.stage);
        setStudioPercent(snapshot.percent);
      },
      () => {
        setStudioStage("completed");
        setStudioPercent(100);
      },
      () => {
        setStudioStage("failed");
      },
    );
    return unsub;
  }, [client, studioRunId]);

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
    client
      .inspectFull(target)
      .then((doc) => {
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
    const nextPath = file.name;
    setServerPath(nextPath);
    if (client) {
      executeInspect(nextPath);
    }
  }

  function handleReinspect() {
    if (serverPath.trim()) {
      executeInspect(serverPath);
    }
  }

  function handleRender(_settings: { quality: string; resolution: string }) {
    if (!client) {
      setInspectState({
        status: "error",
        error: new Error("Server client not available"),
      });
      return;
    }
    const pathToRender = serverPath.trim();
    if (!pathToRender) {
      setInspectState({
        status: "error",
        error: new Error("Server path is required before starting a render"),
      });
      return;
    }
    client
      .startRender(pathToRender)
      .then((handle) => {
        persistActiveRun(handle.runId, pathToRender);
        setActiveRun({ runId: handle.runId, inputPath: pathToRender });
        setStudioRunId(handle.runId);
      })
      .catch((err: unknown) => {
        setInspectState({
          status: "error",
          error: err instanceof Error ? err : new Error(String(err)),
        });
      });
  }

  const layers: readonly StudioLayerRow[] | undefined = useMemo(
    () =>
      inspectState.doc
        ? inspectState.doc.layers.map((layer) => ({
            id: layer.name,
            label: layer.name,
            visible: layer.visible,
            classification: layer.classification,
          }))
        : undefined,
    [inspectState.doc],
  );

  const fileMeta: StudioFileMeta | undefined = inspectState.doc
    ? {
        name:
          selectedFile?.name ??
          serverPath.split(/[/\\]/).filter(Boolean).pop() ??
          "document.psd",
        sizeLabel: selectedFile
          ? `${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB`
          : "",
        dimensions: `${inspectState.doc.width} × ${inspectState.doc.height}`,
        layerCount: inspectState.doc.layer_count,
      }
    : selectedFile
      ? {
          name: selectedFile.name,
          sizeLabel: `${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB`,
        }
      : undefined;

  const studioProgress = useMemo(
    () => (studioRunId ? { percent: studioPercent, stage: studioStage } : null),
    [studioRunId, studioPercent, studioStage],
  );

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
    client.cancel(activeRunId).finally(() => {
      resetActiveRun();
    });
  }

  function handleDownload(): void {
    if (!client || !activeRunId) return;
    client.downloadOutput(activeRunId).then(({ blob, filename }) => {
      triggerDownload(blob, filename);
    }).catch((err: unknown) => {
      console.error("download failed", err);
    });
  }

  const urlsRef = useRef<Map<string, string>>(new Map());
  const pendingRef = useRef<Set<string>>(new Set());

  const handlePlay = useCallback(
    async (id: string) => {
      if (!client) return;
      if (urlsRef.current.has(id) || pendingRef.current.has(id)) return;
      pendingRef.current.add(id);
      try {
        const { blob } = await client.downloadOutput(id);
        const url = URL.createObjectURL(blob);
        let evictedId: string | undefined;
        if (urlsRef.current.size >= 2) {
          const oldest = urlsRef.current.keys().next().value!;
          URL.revokeObjectURL(urlsRef.current.get(oldest)!);
          urlsRef.current.delete(oldest);
          evictedId = oldest;
        }
        urlsRef.current.set(id, url);

        setGalleryState((prev) => {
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
    setGalleryState((prev) => ({
      ...prev,
      items: prev.items.map((item) =>
        item.videoUrl ? { ...item, videoUrl: undefined } : item,
      ),
      featured: prev.featured?.videoUrl
        ? { ...prev.featured, videoUrl: undefined }
        : prev.featured,
    }));
  }, []);

  useEffect(() => {
    return () => {
      urlsRef.current.forEach((url: string) => URL.revokeObjectURL(url));
      urlsRef.current.clear();
    };
  }, []);

  const handleGalleryDownload = useCallback(
    async (id: string) => {
      if (!client) return;
      const { blob, filename } = await client.downloadOutput(id);
      triggerBrowserDownload(blob, filename);
    },
    [client],
  );

  const recentItems = galleryState.featured
    ? galleryState.items.filter((item) => item.id !== galleryState.featured!.id)
    : galleryState.items;

  return createElement(UnifiedSurface, {
    // Studio
    onPickFile: handlePickFile,
    onReinspect: handleReinspect,
    onRender: handleRender,
    layers,
    fileMeta,
    runId: studioRunId,
    progress: studioProgress,
    // Queue
    active: { run: activeRunHandle, progress: activeProgress },
    queued: [],
    completed,
    onPause: handleCancel,
    onCancel: handleCancel,
    onDownload: handleDownload,
    // Gallery
    featured: galleryState.featured ?? null,
    recent: recentItems,
    completedCount: galleryState.items.length,
    loading: galleryState.status === "loading",
    onPlay: (id: string) => void handlePlay(id),
    onGalleryDownload: (id: string) => void handleGalleryDownload(id),
    onRefresh: () => void loadGallery(),
    onClose: handleClose,
  });
}