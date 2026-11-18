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
  useRef,
  useSyncExternalStore,
} from "react";
import { createRoot } from "react-dom/client";
import type { ComponentType } from "react";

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
import { StudioLanding } from "./studio/src/surface_studio_landing_component";

// Shared shell layout (AES506 orphan compliance: shell surface imported by root)
import { ShellLayout } from "./shell/src/surface_shell_layout";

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

const RUN_KEY = "pt-active-run";
const COMPLETED_KEY = "pt-completed-runs";

function loadActiveRun(): string | null {
  try {
    return typeof window !== "undefined" && window.localStorage
      ? window.localStorage.getItem(RUN_KEY)
      : null;
  } catch {
    return null;
  }
}

function clearActiveRun(): void {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.removeItem(RUN_KEY);
    }
  } catch {
    // ignore
  }
}

function loadCompletedRuns(): ReadonlyArray<{ id: string; outputPath?: string | null; sizeBytes?: number | null; durationSeconds?: number }> {
  try {
    const raw = typeof window !== "undefined" && window.localStorage
      ? window.localStorage.getItem(COMPLETED_KEY)
      : null;
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

// ---------------------------------------------------------------------------
// Smart containers
// ---------------------------------------------------------------------------

/**
 * QueueContainer wraps QueueSurface with live client aggregate state.
 * Tracks active renders via watchProgress, persists completed runs locally,
 * and maps aggregate VOs into the passive QueueSurface prop contract.
 */
function QueueContainer() {
  const client = useOptionalClient();
  const [activeRunId, setActiveRunId] = useState<string | null>(() => loadActiveRun());
  const [completed] = useState<ReadonlyArray<CompletedItem>>(() =>
    loadCompletedRuns().map((r) => ({
      id: r.id,
      inputPath: "",
      outputPath: r.outputPath ?? undefined,
      sizeBytes: r.sizeBytes ?? undefined,
      durationSeconds: r.durationSeconds ?? 0,
      imageSrc: undefined,
    }))
  );
  const [currentStage, setCurrentStage] = useState<string | null>(null);
  const [currentPercent, setCurrentPercent] = useState<number>(0);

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
      () => {
        // on complete — persisted item is handled by handleStartRender callers
      },
      () => {
        setCurrentStage(null);
        setCurrentPercent(0);
      },
    );
    return unsub;
  }, [client, activeRunId]);

  const activeRun: RunHandle | null = activeRunId
    ? { run_id: activeRunId, state: currentStage ?? "pending", input_path: "" }
    : null;
  const activeProgress: ProgressSnapshot | null = activeRunId
    ? { run_id: activeRunId, stage: currentStage ?? "idle", current: 0, total: 100, percent: currentPercent, message: "" }
    : null;

  function handleCancel(): void {
    if (!client || !activeRunId) return;
    client.cancel(activeRunId).finally(() => {
      setActiveRunId(null);
      clearActiveRun();
      setCurrentStage(null);
      setCurrentPercent(0);
    });
  }

  return createElement(QueueSurface, {
    active: { run: activeRun, progress: activeProgress },
    queued: [],
    completed,
    onPause: handleCancel,
    onCancel: handleCancel,
    onDownload: (_id: string) => undefined,
  });
}

/**
 * StudioContainer wraps StudioLanding with a live onRender handler
 * that drives the backend through the client aggregate.
 */
function StudioContainer() {
  const client = useOptionalClient();
  return createElement(StudioLanding, {
    onRender: client
      ? (_settings: { quality: string; resolution: string }) => {
          // In a future PR the studio UI will expose an input path picker.
          // For now startRender requires a path; the user provides one via
          // an input field added in the next iteration. This stub logs so
          // the wire is verified end-to-end without a blocking prompt.
          console.warn("studio-render: provide inputPath before calling startRender");
        }
      : undefined,
  });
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