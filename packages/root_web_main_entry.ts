/**
 * Web UI composition root (AES root layer).
 *
 * Hash-based routing for 4 standalone pages: Home (/), Studio (#studio),
 * Queue (#queue), Gallery (#gallery). All pages share one reusable header
 * (HeaderMenu) and one shared hero (HeaderMenuHero) from header/.
 */

import {
  StrictMode,
  createElement,
  useState,
  useEffect,
  useCallback,
  useMemo,
  useRef,
  useSyncExternalStore,
} from "react";
import { createRoot } from "react-dom/client";
import type { ComponentType, ChangeEvent, KeyboardEvent } from "react";

import { createWebDependencies } from "./root_web_container.js";
import {
  ClientProvider,
  useOptionalClient,
} from "./shell/src/surface_client_hook.js";
import {
  QueueSurface,
  type CompletedItem,
  type RunHandle,
  type ProgressSnapshot,
} from "./queue/src/surface_queue_component";

// Home surfaces
import { HomeHero } from "./home/src/surface_home_hero_view";
import { HomeFeatures } from "./home/src/surface_home_features_layout";
import { ShowcaseGrid } from "./home/src/surface_home_showcase_grid_component";
import { HomeWorkflow } from "./home/src/surface_home_workflow_view";
import { HomeCtaSection } from "./home/src/surface_home_cta_section_component";
import { HomePageLayout } from "./home/src/surface_home_page_layout";
import { HOME_ROUTES } from "./home/src/surface_home_router";
import { homeStore } from "./home/src/surface_home_store";

// Shared header + hero (single source of truth for all pages)
import { HeaderMenu, HeaderMenuHero } from "./header/src/index";

// Shared footer (single source of truth for all pages)
import { Footer } from "./footer/src/index";

// Gallery surfaces
import {
  GallerySurface,
  type GalleryFeatured,
  type GalleryItem,
} from "./gallery/src/surface_gallery_component";

// Studio surfaces
import {
  StudioLanding,
  type StudioLayerRow,
  type StudioFileMeta,
} from "./studio/src/surface_studio_landing_component";
import type { InspectFullVO } from "./shared/src/client/taxonomy_client_vo.js";

// Shared shell layout (AES506 orphan compliance: shell surface imported by root)
import { ShellLayout } from "./shell/src/surface_shell_layout";

// Side-effect-free localStorage-backed run persistence helpers.
import {
  loadActiveRun,
  clearActiveRun,
  persistActiveRun,
  loadCompletedRuns,
  COMPLETED_KEY,
} from "./root_run_container.js";
import type { ActiveRunRecord, CompletedRunRecord } from "./root_run_container.js";

// Shared header + hero re-exported for AES506 surface-orphan compliance.
export { HeaderMenu, HeaderMenuHero };

// Shared footer re-exported for AES506 surface-orphan compliance.
export { Footer };

export const registry = {
  HeaderMenu,
  HeaderMenuHero,
  Footer,
  QueueSurface,
  GallerySurface,
  StudioLanding,
  HOME_ROUTES,
};

// ---------------------------------------------------------------------------
// Home
// ---------------------------------------------------------------------------

/**
 * Home route branch: renders HomePageLayout with all section surfaces
 * composed as ReactNode slots. Subscribes to homeStore via
 * useSyncExternalStore so transient UI state (queueCount, isMobileMenuOpen)
 * re-renders the header on mutation.
 */
function HomeRoot() {
  const state = useSyncExternalStore(
    homeStore.subscribe,
    homeStore.getState,
    () => ({ queueCount: 0, isMobileMenuOpen: false }),
  );

  const header = createElement(HeaderMenu, {
    brandName: "Timelapse Studio",
    brandIcon: "motion_photos_on",
    queueCount: state.queueCount,
    activePage: "home",
    navLinks: [
      { id: "home", label: "Home", href: "#", active: true },
      { id: "studio", label: "Studio", href: "#studio" },
      { id: "queue", label: "Queue", href: "#queue" },
      { id: "gallery", label: "Gallery", href: "#gallery" },
    ],
    isMobileMenuOpen: state.isMobileMenuOpen,
    onSettings: () => homeStore.toggleMobileMenu(),
    user: {
      name: "Devin Atelier",
      plan: "Pro License",
      initials: "DA",
    },
  });

  const hero = createElement(HomeHero, {
      tag: "PSD to Video Engine",
      headline: "Layered PSD",
      headlineAccent: "Cinematic Timelapse.",
      subhead:
        "Instant apparel timelapses from your Photoshop layers. 1080p 60 FPS.",
      primaryCta: {
        label: "Open Studio",
        icon: "play_circle",
        href: "#studio",
        variant: "white",
      },
      secondaryCta: {
        label: "Examples",
        icon: "visibility",
        href: "#showcase",
        variant: "subtle",
      },
      metrics: [
        { value: "60 FPS", label: "Smooth Motion" },
        { value: "1080p", label: "Full HD" },
        { value: "< 15s", label: "Cloud Render" },
      ],
      canvasLabel: "STUDIO_CANVAS // HOODIE_01.psd",
      canvasFps: "1080p • 60fps",
      canvasStatus: "live",
    });

  return createElement(HomePageLayout, {
    header,
    hero,
    features: createElement(HomeFeatures, {
      eyebrow: "Architecture",
      heading: "Engineered for Apparel Designers",
      description:
        "Automatic layer parsing and sewing reconstruction in seconds.",
      cards: [
        {
          id: "psd-native",
          icon: "folder_special",
          title: "Instant PSD Parsing",
          body: "Auto-detects artboards, stitching layers, and textures.",
          footLabel: "Direct .PSD Upload",
          footValue: "Photoshop Native",
        },
        {
          id: "layer-ordering",
          icon: "reorder",
          title: "Layer Sequencing",
          body: "Drag-and-drop assembly layers with smooth easing.",
          footLabel: "Non-Destructive",
          footValue: "Precision Easing",
        },
        {
          id: "render-export",
          icon: "movie",
          title: "Cinematic Export",
          body: "Crisp 60 FPS video formatted for Reels and lookbooks.",
          footLabel: "1080p 60FPS",
          footValue: "MP4 / H.264",
        },
      ],
    }),
    showcase: createElement(ShowcaseGrid, {
      eyebrow: "Curated Renders",
      heading: "Designer Showcase",
      cards: [
        {
          id: "hoodie",
          imageSrc:
            "https://lh3.googleusercontent.com/aida-public/AB6AXuDiVhVt4pEDV_QeLipSAh41IOfkDBNyXrTjR1KSdeE_3ik_qXGL3MVpPH-MH2Dzz2h92YlM8ntXvnUmZDoovAkv8h4-y-6EuLyDI0vj6vn4gv5LuW4NomHzCGaAkPvaBQTGe7jZtT1JGQP2E23RqRNh2iEEI2pWU4-_erwofVWfg-9sW1ieoGP5i-ybhWNCGOjLiMS0oAzjgf-Y59vjSYLzOJFkAn-jWBCDPKMVYoK8",
          imageAlt: "Streetwear hoodie sketch",
          duration: "00:22",
          layerBadge: "HOODIE // 12 LAYERS",
          title: "Streetwear Oversize Hoodie",
          description:
            "Dropped shoulder, kangaroo pocket & plastisol print.",
          author: "Devin Atelier",
          previewHref: "#showcase",
        },
        {
          id: "pants",
          imageSrc:
            "https://lh3.googleusercontent.com/aida-public/AB6AXuAtgbzI6rJYYK2gLfZ8Luth-kDtzznM5Bs-p2V9BBSfrZWLUDIABtpuOCqfkw8eVVlvEks6ANhGzb1hnhTA__-MEcTWl6SdNty_w4lKvOkIgg0VqTMrs8do5HpMpmmgiZeZklwECAqRbS2656Uyp1FCL3MyNPr7SsJZ6WGxiXCcXwcautoVXSrQqAa4Fpdz6PMmlAGgEGXOl8lgUpCQM5PxifIymQAhaO71KWRdJLtb",
          imageAlt: "Cyberpunk techwear bomber",
          duration: "00:18",
          layerBadge: "JACKET // 24 LAYERS",
          title: "Cyberpunk Techwear Bomber",
          description:
            "Waterproof zippers, utility webbing & reflective trim.",
          author: "Kuro Studio",
          previewHref: "#showcase",
        },
        {
          id: "shirt",
          imageSrc:
            "https://lh3.googleusercontent.com/aida-public/AB6AXuAut7-hE1iYWSISJKNkf9zM46r7TS-r4AAd0tEnd5fsYGm_ghflC8xlBXjHxDPzJ7qOlvt6KCnTGILKpnO7p249z_P4E2WfC5-fudrhbihPoWS6Tl4Nac2hgWO5sxgK2PnJLUFrUo4vEWsVq6oVIn9yGdACSeAZCzFi6xlPI6NnBH85XTtJkOLLMVVPVhAHK0wakRm2K4i9nhbK5_xFde9a6ZiGLUDBHbGVOoTenw7V",
          imageAlt: "Denim jacket illustration",
          duration: "00:24",
          layerBadge: "DENIM // 18 LAYERS",
          title: "Acid-Wash Denim Jacket",
          description:
            "Distressed wash texture, triple stitch & brass buttons.",
          author: "Heritage Craft",
          previewHref: "#showcase",
        },
      ],
    }),
    workflow: createElement(HomeWorkflow, {
      eyebrow: "Workflow",
      heading: "Three Steps From PSD to Video",
      description:
        "From raw PSD file to finished video in under 60 seconds.",
      steps: [
        {
          number: "01",
          title: "Upload PSD",
          body: "Drop your layered apparel file. Layers & paths read instantly.",
        },
        {
          number: "02",
          title: "Order Layers",
          body: "Drag layers to sequence bottom-to-top assembly & timing.",
        },
        {
          number: "03",
          title: "Render & Export",
          body: "Export watermark-free 60 FPS video ready for socials.",
        },
      ],
    }),
    cta: createElement(HomeCtaSection, {
      eyebrow: "Get Started",
      heading: "Create Your Timelapse",
      body: "Turn layered apparel concepts into video showcases instantly.",
      primaryCta: {
        label: "Open Studio",
        icon: "bolt",
        href: "#studio",
        variant: "white",
      },
      secondaryCta: {
        label: "Explore",
        icon: "visibility",
        href: "#showcase",
        variant: "subtle",
      },
    }),
    footer: createElement(Footer, APP_FOOTER),
  });
}

// ---------------------------------------------------------------------------
// App pages — all share HeaderMenu + HeaderMenuHero
// ---------------------------------------------------------------------------

export const APP_ROUTES: string[] = ["/queue", "/gallery", "/studio"];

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
    const unsub = client.watchProgress(
      activeRunId,
      () => {}, // status — not surfaced directly
      (stageObj) => setCurrentStage(stageObj.stage),
      (snapshot) => {
        setCurrentStage(snapshot.stage);
        setCurrentPercent(snapshot.percent);
      },
      (meta) => {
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
      () => {
        setCurrentStage(null);
        setCurrentPercent(0);
      },
    );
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
    client.cancel(activeRunId).finally(() => {
      resetActiveRun();
    });
  }

  const handleDownload = useCallback((itemId: string) => {
    if (!client) return;
    client.downloadOutput(itemId).then(({ blob, filename }) => {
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

/**
 * StudioContainer (smart container):
 * Owns `selectedFile`, `inspectState`, `serverPath` (editable text field
 * pre-filled from `File.name`, labelled "absolute path on the server").
 * Drives `client.inspectFull(serverPath)` on file pick / drop / re-inspect,
 * and maps the resulting `InspectFullVO` into passive `StudioLanding` props.
 */
export function StudioContainer() {
  const client = useOptionalClient();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  // Prefill the server-path field from the persisted active run's inputPath
  // so re-entering Studio after navigating to #queue resumes the path.
  const [serverPath, setServerPath] = useState<string>(() => {
    const stored = loadActiveRun();
    return stored?.inputPath ?? "";
  });
  const [inspectState, setInspectState] = useState<InspectState>({
    status: "idle",
  });

  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [currentStage, setCurrentStage] = useState<string>("idle");
  const [currentPercent, setCurrentPercent] = useState<number>(0);

  useEffect(() => {
    if (!client || !activeRunId) return;
    // Only subscribe to progress while the Studio page is the active route.
    if (window.location.hash.slice(1) !== "studio") return;
    const unsub = client.watchProgress(
      activeRunId,
      () => {},
      (stageObj) => setCurrentStage(stageObj.stage),
      (snapshot) => {
        setCurrentStage(snapshot.stage);
        setCurrentPercent(snapshot.percent);
      },
      () => {
        setCurrentStage("completed");
        setCurrentPercent(100);
      },
      () => {
        setCurrentStage("failed");
      },
    );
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
        setActiveRunId(handle.runId);
        setCurrentStage("planning");
        setCurrentPercent(0);
        window.location.hash = "#queue";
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
            "Absolute path to the PSD on the server hosting the API. Required for server-side inspection and render.",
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
        "absolute path on the server:",
      ),
      createElement("input", {
        id: "pt-studio-server-path-input",
        "data-testid": "studio-server-path-input",
        type: "text",
        "aria-label": "absolute path on the server",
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
      layers,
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
function GalleryContainer() {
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
        const { blob } = await client.downloadOutput(id);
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
      const { blob, filename } = await client.downloadOutput(id);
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

// ---------------------------------------------------------------------------
// App pages
// ---------------------------------------------------------------------------
const APP_NAV_LINKS = [
  { id: "home", label: "Home", href: "#" },
  { id: "studio", label: "Studio", href: "#studio" },
  { id: "queue", label: "Queue", href: "#queue" },
  { id: "gallery", label: "Gallery", href: "#gallery" },
];

const APP_USER = {
  name: "Devin Atelier",
  plan: "Pro License",
  initials: "DA",
};

const APP_HEADER = {
  brandName: "Timelapse Studio",
  brandIcon: "motion_photos_on",
};

const APP_FOOTER = {
  copyright: "© 2026 PSD Timelapse",
};

// ---------------------------------------------------------------------------
// App pages
// ---------------------------------------------------------------------------

/** Queue page: ShellLayout wraps shared header + hero + QueueSurface + footer. */
function QueueRoot() {
  return createElement(
    ShellLayout,
    {
      header: createElement(HeaderMenu, {
        ...APP_HEADER,
        queueCount: 0,
        activePage: "queue",
        navLinks: APP_NAV_LINKS,
        isMobileMenuOpen: false,
        onSettings: () => {},
        user: APP_USER,
      }),
      hero: createElement(HeaderMenuHero, {
        tag: "Queue",
        headline: "Render Queue",
        headlineAccent: "Track your active renders.",
        subhead:
          "Monitor render progress, pause/cancel runs, and access completed output files.",
        metrics: [
          { value: "—", label: "Rendering" },
          { value: "—", label: "Pending" },
          { value: "—", label: "Ready to download" },
        ],
      }),
      footer: createElement(Footer, APP_FOOTER),
    },
    createElement(QueueContainer),
  );
}

/** Gallery page: ShellLayout wraps shared header + hero + GalleryContainer + footer. */
function GalleryRoot() {
  return createElement(
    ShellLayout,
    {
      header: createElement(HeaderMenu, {
        ...APP_HEADER,
        queueCount: 0,
        activePage: "gallery",
        navLinks: APP_NAV_LINKS,
        isMobileMenuOpen: false,
        onSettings: () => {},
        user: APP_USER,
      }),
      hero: createElement(HeaderMenuHero, {
        tag: "Gallery",
        headline: "Designer Showcase",
        headlineAccent: "Curated apparel renders.",
        subhead:
          "Browse featured and recent PSD-to-video timelapse renders from the community.",
        metrics: [
          { value: "—", label: "Total renders" },
          { value: "Featured", label: "Latest" },
          { value: "1080p 60fps", label: "Export quality" },
        ],
      }),
      footer: createElement(Footer, APP_FOOTER),
    },
    createElement(GalleryContainer),
  );
}

/** Studio page: ShellLayout wraps shared header + StudioContainer + footer. No hero. */
function StudioRoot() {
  return createElement(
    ShellLayout,
    {
      header: createElement(HeaderMenu, {
        ...APP_HEADER,
        queueCount: 0,
        activePage: "studio",
        navLinks: APP_NAV_LINKS,
        isMobileMenuOpen: false,
        onSettings: () => {},
        user: APP_USER,
      }),
      footer: createElement(Footer, APP_FOOTER),
    },
    createElement(StudioContainer),
  );
}

// Route resolution: app routes win, then the home table, then the
// home fallback. Re-renders on hashchange/popstate so navigation after
// mount switches the mounted branch.
export function resolveRootComponent(): ComponentType<{}> {
  const rawHash = window.location.hash.slice(1);
  const hash = rawHash ? `/${rawHash}` : window.location.pathname;
  if (hash === "/queue") return QueueRoot;
  if (hash === "/gallery") return GalleryRoot;
  if (hash === "/studio") return StudioRoot;
  return HOME_ROUTES.includes(hash) ? HomeRoot : HomeRoot;
}

export { HomeRoot, QueueRoot, GalleryRoot, StudioRoot, GalleryContainer };

function RootRouter() {
  const [Component, setComponent] =
    useState<ComponentType<{}>>(resolveRootComponent);

  useEffect(() => {
    const onNavigate = () => setComponent(resolveRootComponent);
    window.addEventListener("hashchange", onNavigate);
    window.addEventListener("popstate", onNavigate);
    return () => {
      window.removeEventListener("hashchange", onNavigate);
      window.removeEventListener("popstate", onNavigate);
    };
  }, []);

  return createElement(Component);
}

const rootEl = document.getElementById("root");
if (rootEl) {
  const deps = createWebDependencies();
  const app = createElement(StrictMode, null, createElement(RootRouter));
  createRoot(rootEl).render(
    createElement(ClientProvider, { client: deps.client, children: app }),
  );
}