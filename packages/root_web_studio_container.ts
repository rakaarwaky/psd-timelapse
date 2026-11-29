/**
 * Studio smart container for the PSD Timelapse AES root layer.
 *
 * Wraps StudioLanding with live client-aggregate state, PSD parse/validate,
 * and render dispatch wiring.
 */

import {
  useState,
  useEffect,
  useMemo,
  useCallback,
  createElement,
} from "react";

import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import {
  StudioLanding,
  type StudioLayerRow,
  type StudioFileMeta,
} from "./studio/src/surface_studio_landing_component";
import type {
  IPsdAggregate,
  PsdDocumentVO,
  LayerVO,
} from "./shared/src/psd/index.js";
import { createPsdAggregate } from "./psd/src/root_psd_container.js";
import {
  downloadOutputAggregate,
  inspectFull,
  startRender,
  triggerBrowserDownload,
  uploadFile,
  watchProgress,
} from "./root_web_container_entry.js";
import type { InspectFullVO } from "./shared/src/client/taxonomy_client_vo.js";
import {
  clearActiveRun,
  loadActiveRun,
  loadCompletedRuns,
  persistActiveRun,
} from "./root_run_container.js";

/** Metadata describing the completed render, surfaced in the preview modal. */
export interface StudioRenderInfo {
  readonly runId: string;
  readonly filename?: string;
  readonly durationSeconds?: number;
  readonly sizeBytes?: number;
  readonly codec: string;
}

// ---------------------------------------------------------------------------
// Studio smart container
// ---------------------------------------------------------------------------

interface InspectState {
  readonly status: "idle" | "loading" | "error" | "ready";
  readonly doc?: InspectFullVO;
  readonly error?: Error;
}

/**
 * Map an arbitrary thrown value onto a message that is safe to show a user.
 *
 * Backend/network errors can carry absolute server paths, library internals,
 * or raw file names; echoing them into React state leaks the server layout to
 * whoever is looking at the panel. A fixed set of user-facing messages is
 * chosen by error kind instead, and the original detail is kept off the wire.
 *
 * Exported so the fallback logic can be unit-tested directly (defect G4).
 */
export function safeErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof Error) {
    // Network/transport errors already use user-safe fixed strings
    // ("Request timed out", "Request cancelled by caller"); anything else is
    // treated as backend detail and replaced with the fallback.
    const safe = [
      "Request timed out",
      "Request cancelled by caller",
      "Server client not available",
      "Could not connect to the render server. The preview will retry when you reload.",
      "Server client or PSD aggregate not available",
    ];
    if (safe.includes(err.message)) return err.message;
    return fallback;
  }
  return fallback;
}

export interface StudioContainerProps {
  readonly psdAggregate?: IPsdAggregate;
}

/**
 * Authorization guard for layer edits: only a layer that belongs to the
 * active document may be mutated. An unknown id is rejected here instead of
 * silently reaching the aggregate, so a stale panel row cannot mutate
 * server state. Exported so the rejection path can be unit-tested directly.
 */
export function isLayerInDocument(
  doc: PsdDocumentVO | null,
  layerId: string,
): boolean {
  return doc?.layers.some((layer) => layer.id === layerId) ?? false;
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
  // Optional composite preview image URL for the picked/inspected PSD.
  // Left undefined here; the backend inspect endpoint fills it later.
  const [previewUrl, setPreviewUrl] = useState<string | undefined>(undefined);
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
  // Render output state: the MP4 object URL shown by the preview modal
  // (distinct from the composite-image `previewUrl` above), the in-memory
  // blob kept so the URL can be recreated after a modal-close revocation,
  // caption metadata, and a download-failure flag.
  const [renderPreviewUrl, setRenderPreviewUrl] = useState<string | undefined>(undefined);
  const [renderBlob, setRenderBlob] = useState<Blob | null>(null);
  const [renderInfo, setRenderInfo] = useState<StudioRenderInfo | null>(null);
  const [renderError, setRenderError] = useState<string | null>(null);
  // True while the fallback downloadOutputAggregate call is in flight;
  // disables the download button to prevent double-triggering.
  const [renderDownloading, setRenderDownloading] = useState(false);

  /** Download the rendered MP4 for `runId` and wire the preview state. Returns true on success. */
  const fetchRenderOutput = useCallback(
    async (runId: string, meta?: { size_bytes?: number | null }): Promise<boolean> => {
      if (!client) {
        setRenderError("Could not connect to the render server. The preview will retry when you reload.");
        return false;
      }
      try {
        const { blob, filename, sizeBytes } = await downloadOutputAggregate(client, runId);
        setRenderBlob(blob);
        setRenderPreviewUrl(URL.createObjectURL(blob));
        setRenderError(null);
        setRenderInfo({
          runId,
          filename: filename || `render-${runId}.mp4`,
          sizeBytes: meta?.size_bytes ?? (sizeBytes > 0 ? sizeBytes : undefined),
          durationSeconds:
            loadCompletedRuns().find((r) => r.id === runId)?.durationSeconds ?? undefined,
          codec: "H.264",
        });
        return true;
      } catch (err: unknown) {
        console.error(`downloadOutputAggregate failed for run ${runId}`, err);
        setRenderError("Could not load the rendered preview.");
        return false;
      }
    },
    [client],
  );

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
      onComplete: (meta) => {
        setCurrentStage("completed");
        setCurrentPercent(100);
        void fetchRenderOutput(activeRunId, meta);
      },
      onError: () => {
        setCurrentStage("failed");
      },
    });
    return unsub;
  }, [client, activeRunId, fetchRenderOutput]);

  // Mount-time reconciliation: consume a persisted active run. A run already
  // present in the completed cache is terminal — fetch its output directly
  // and clear the record so it is not re-consumed. Otherwise re-subscribe to
  // watchProgress so an in-flight run keeps streaming progress.
  useEffect(() => {
    if (!client) return;
    const stored = loadActiveRun();
    if (!stored) return;
    // Guard: skip the terminal fetch if activeRunId already tracks this run
    // (e.g. a re-render after the first pass already called fetchRenderOutput).
    if (activeRunId === stored.runId) return;
    const terminal = loadCompletedRuns().some((r) => r.id === stored.runId);
    if (terminal) {
      setCurrentStage("completed");
      setCurrentPercent(100);
      void fetchRenderOutput(stored.runId).then((ok) => {
        if (ok) clearActiveRun();
      });
      return;
    }
    setActiveRunId((prev) => prev ?? stored.runId);
  }, [client, fetchRenderOutput]);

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
        // Defect D #2: clear psdDoc before installing the freshly inspected
        // document so the panel never shows stale layers from a previous inspect.
        setPsdDoc(null);
        setEditedInspectDoc(null);
        setPreviewUrl(undefined);
        setActiveLayerId(doc.layers[0]?.name ? "layer-0" : null);
        setInspectState({ status: "ready", doc });
      })
      .catch((err: unknown) => {
        setInspectState({
          status: "error",
          error: new Error(safeErrorMessage(err, "Could not inspect the PSD file")),
        });
      });
  }

  function handlePickFile(file: File) {
    // Defect D #1: clear any previously selected file so a corrupt/invalid
    // pick never leaves stale "document valid" state behind.
    setSelectedFile(null);
    setPsdDoc(null);
    setEditedInspectDoc(null);
    setPreviewUrl(undefined);
    setActiveLayerId(null);
    setSelectedFile(file);

    if (!client || !psdAggregate) {
      setInspectState({
        status: "error",
        error: new Error("Server client or PSD aggregate not available"),
      });
      return;
    }
    setInspectState({ status: "loading" });

    // Defect C: the backend (/inspect → psd-tools) is the only party with
    // real layer data. Upload then inspect_full, and use the InspectFullVO
    // as the single source of truth for the layer panel.
    // Defect D #4: the file is read once by uploadFile rather than re-read
    // by both validate and parsePsdFile (the old double-read).
    psdAggregate
      .execute({ operation: "validate", file })
      .then((out) => {
        let validation = out.validation;
        if (!validation) {
          validation = {
            valid: false,
            errors: ["validate returned no validation result"],
            summary: {},
            layerCount: 0,
          };
        }
        if (!validation.valid) {
          // Client-side validation errors are generated locally (extension,
          // magic bytes, size) and carry no server detail, so they are safe
          // to show verbatim and tell the user what is wrong with the file.
          setInspectState({
            status: "error",
            error: new Error(validation.errors?.join("; ") || "Invalid PSD file"),
          });
          return;
        }
        // Defect C: the backend (/inspect → psd-tools) is the only party
        // with real layer data. Upload then inspect_full, and use the
        // InspectFullVO as the single source of truth for the layer panel.
        // Defect D #4: the file is read once (by uploadFile) rather than
        // re-read by both validate and parsePsdFile (the old double-read).
        return uploadFile(client, file)
          .then((uploaded) => {
            const path = uploaded.path;
            if (!path) {
              // AES304: report the missing-path condition through the
              // inspect error state instead of throwing a PANIC.
              setInspectState({
                status: "error",
                error: new Error("Upload succeeded but server returned no path"),
              });
              return undefined;
            }
            setServerPath(path);
            return inspectFull(client, path);
          })
          .then((inspect) => {
            if (!inspect) return;
            // Convert the InspectFullVO into an editable PsdDocumentVO while
            // keeping inspectState.doc as the authoritative source of truth.
            const doc = convertInspectToDocument(inspect, file);
            setPsdDoc(doc);
            setEditedInspectDoc(null);
            setPreviewUrl(undefined);
            setActiveLayerId(inspect.layers[0] ? `layer-0` : null);
            setInspectState({ status: "ready", doc: inspect });
          });
      })
      .catch((err: unknown) => {
        setInspectState({
          status: "error",
          error: new Error(safeErrorMessage(err, "Could not read the PSD file")),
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
        error: new Error("Could not connect to the render server. The preview will retry when you reload."),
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
          error: new Error(safeErrorMessage(err, "Could not upload the PSD file")),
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
      // A new render invalidates the previous preview: revoke the stale
      // object URL and reset the output state before the run begins.
      if (renderPreviewUrl) {
        URL.revokeObjectURL(renderPreviewUrl);
      }
      setRenderPreviewUrl(undefined);
      setRenderBlob(null);
      setRenderInfo(null);
      setRenderError(null);
      setRenderDownloading(false);
      persistActiveRun(runId, pathToRender);
      setActiveRunId(runId);
      setCurrentStage("planning");
      setCurrentPercent(0);
      window.location.hash = "#queue";
    } catch (err: unknown) {
      setInspectState({
        status: "error",
        error: new Error(safeErrorMessage(err, "Could not start the render")),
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

  /** Convert an InspectFullVO (backend source of truth) into an editable PsdDocumentVO. */
  const convertInspectToDocument = useCallback(
    (inspect: InspectFullVO, file: File | null): PsdDocumentVO => {
      const layers: LayerVO[] = inspect.layers.map((l, index) => ({
        id: `layer-${index}`,
        name: l.name,
        visible: l.visible,
        bounds: l.bounds,
        classification: l.classification,
      }));
      return {
        width: inspect.width,
        height: inspect.height,
        layerCount: layers.length,
        layers,
        colorMode: undefined,
        previewUrl: undefined,
        sourceFile: file
          ? { name: file.name, sizeBytes: file.size, type: file.type }
          : undefined,
      };
    },
    [],
  );

  const handleSelectLayer = useCallback((layerId: string) => {
    setActiveLayerId(layerId);
  }, []);

  /** Wire layer visibility toggles to the backend psd aggregate `toggle_visibility` operation. */
  const handleToggleVisibility = useCallback(
    async (layerId: string, visible: boolean) => {
      const currentDoc = resolveCurrentDoc();
      if (!currentDoc) return;
      // Authorization: only a layer that belongs to the active document may
      // be toggled. An unknown id is rejected here instead of silently
      // reaching the aggregate, so a stale panel row cannot mutate server
      // state.
      if (!isLayerInDocument(currentDoc, layerId)) {
        setInspectState({
          status: "error",
          error: new Error(`Layer ${layerId} is not part of the active document`),
        });
        return;
      }
      try {
        const out = await psdAggregate.execute({
          operation: "toggle_visibility",
          document: currentDoc,
          layerId,
          visible,
        });
        if (out.document) {
          if (psdDoc) {
            setPsdDoc(out.document);
          } else {
            setEditedInspectDoc(out.document);
          }
        }
      } catch (err: unknown) {
        setInspectState({
          status: "error",
          error: new Error(safeErrorMessage(err, "Could not toggle layer visibility")),
        });
        // Revert the panel's optimistic visibility flip: re-issue the
        // unchanged document so the panel re-syncs its local hidden set
        // from props.
        if (psdDoc) {
          setPsdDoc((prev) => (prev ? { ...prev } : prev));
        } else {
          setEditedInspectDoc((prev) => (prev ? { ...prev } : prev));
        }
      }
    },
    [psdDoc, psdAggregate, resolveCurrentDoc],
  );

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
      setInspectState({
        status: "error",
        error: new Error(safeErrorMessage(err, "Could not reorder the layers")),
      });
    }
  }, [resolveCurrentDoc, psdAggregate, psdDoc]);

  const handleRearrangeLayers = useCallback(async (fromIndex: number, toIndex: number) => {
    const currentDoc = resolveCurrentDoc();
    if (!currentDoc) return;
    try {
      const activeMoved =
        activeLayerId !== null &&
        currentDoc.layers.findIndex((layer) => layer.id === activeLayerId) === fromIndex;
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
        if (activeMoved) {
          setActiveLayerId(out.document.layers[toIndex]?.id ?? activeLayerId);
        }
      }
    } catch (err: unknown) {
      setInspectState({
        status: "error",
        error: new Error(safeErrorMessage(err, "Could not rearrange the layers")),
      });
    }
  }, [resolveCurrentDoc, psdAggregate, psdDoc, activeLayerId]);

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

  // Recreate a fresh object URL from the retained blob each time the preview
  // modal opens: the canvas revokes the URL on modal close and unmount, so
  // a reopened modal must not reuse a revoked URL.
  const handlePreviewOpen = useCallback(() => {
    if (!renderBlob) return;
    setRenderPreviewUrl(URL.createObjectURL(renderBlob));
  }, [renderBlob]);

  const handleDownloadRender = useCallback(() => {
    // On the fetch-failure path renderInfo is never populated, so Retry
    // (which calls this handler) would otherwise be dead. Re-attempt the
    // terminal fetch in that case; keep renderError cleared on success.
    if (!renderInfo) {
      if (activeRunId) {
        void fetchRenderOutput(activeRunId);
      }
      return;
    }
    // Reuse the retained blob when present instead of re-downloading; fall
    // back to the aggregate download only when no blob is retained.
    if (renderBlob) {
      triggerBrowserDownload(
        renderBlob,
        renderInfo.filename || `render-${renderInfo.runId}.mp4`,
      );
      return;
    }
    if (!client) return;
    setRenderDownloading(true);
    downloadOutputAggregate(client, renderInfo.runId)
      .then(({ blob, filename }) => {
        triggerBrowserDownload(blob, filename || renderInfo.filename || `render-${renderInfo.runId}.mp4`);
      })
      .catch((err: unknown) => {
        console.error(`downloadOutput failed for run ${renderInfo.runId}`, err);
        setRenderError(safeErrorMessage(err, "Could not download the rendered output."));
      })
      .finally(() => {
        setRenderDownloading(false);
      });
  }, [client, renderInfo, renderBlob, activeRunId, fetchRenderOutput]);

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
        onChange: (e) =>
          setServerPath((e.target as HTMLInputElement).value),
        onKeyDown: (e) => {
          if (e.key === "Enter") {
            handleReinspect();
          }
        },
        style: {
          flex: 1,
          padding: "6px 10px",
          borderRadius: "4px",
          border: "1px solid rgba(255, 255, 255, 0.12)",
          background: "rgba(255, 255, 255, 0.04)",
          color: "var(--pt-text, #e6e8ec)",
          fontSize: "12px",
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
      onToggleVisibility: handleToggleVisibility,
      layers,
      activeLayerId: activeLayerId ?? undefined,
      fileMeta,
      status: inspectState.status,
      previewUrl,
      renderPreviewUrl,
      renderError,
      renderInfo,
      renderDownloading,
      onDownloadRender: handleDownloadRender,
      onPreviewOpen: handlePreviewOpen,
      runId: activeRunId,
      progress,
    }),
  );
}