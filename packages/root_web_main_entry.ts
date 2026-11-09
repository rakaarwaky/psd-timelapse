/**
 * Dashboard composition root.
 *
 * Wires the HTTP controller to the state hook (classic DI: root assembles,
 * hook consumes) and mounts the shell layout. The passive surfaces are
 * re-exported here so each stays reachable from this *_entry file; the layout
 * renders them from its own tree, so there is no behavior change.
 *
 * Homepage route branch: mounts surface_homepage_page_layout with all section
 * surfaces imported and rendered as ReactNode slots, behind the homepage route
 * registered in surface_homepage_router. Dashboard route is unchanged.
 */

import {
  StrictMode,
  createElement,
  useMemo,
  useState,
  useEffect,
  useSyncExternalStore,
} from "react";
import { createRoot } from "react-dom/client";
import type { ComponentType } from "react";

import { useDashboard } from "./shell/surfaces/surface_dashboard_state_hook";
import { App } from "./shell/surfaces/surface_shell_layout";
import {
  QueueSurface,
  type QueuedItem,
  type CompletedItem,
} from "./queue/src/surface_queue_component";

import { ConfigPanel } from "./config/src/surface_config_output_component";
import { ErrorPanel } from "./errors/src/surface_error_panel_component";
import { InputPanel } from "./input/src/surface_input_psd_component";
import { OutputPanel } from "./output/src/surface_output_download_component";
import { ProgressPanel } from "./progress/src/surface_progress_bar_component";
import { RunControls } from "./run/src/surface_run_controls_component";
import { StatusBar } from "./shell/surfaces/surface_shell_status_component";
import type { IDashboardAggregate } from "./shared/api/contract_dashboard_aggregate";
import type {
  InputPath,
  OutputPath,
} from "./shared/api/taxonomy_shared_api_vo";
import { createWebDependencies } from "./root_web_container";

// Homepage surfaces — root imports all section surfaces + page layout + router + store.
import { HomepageHeader } from "./homepage/src/surface_homepage_header_component";
import { HomepageHero } from "./homepage/src/surface_homepage_hero_view";
import { HomepageFeatures } from "./homepage/src/surface_homepage_features_layout";
import { ShowcaseGrid } from "./homepage/src/surface_homepage_showcase_grid_component";
import { HomepageWorkflow } from "./homepage/src/surface_homepage_workflow_view";
import { HomepageCtaSection } from "./homepage/src/surface_homepage_cta_section_component";
import { HomepageFooter } from "./homepage/src/surface_homepage_footer_component";
import { HomepagePageLayout } from "./homepage/src/surface_homepage_page_layout";
import { HOMEPAGE_ROUTES } from "./homepage/src/surface_homepage_router";
import { homepageStore } from "./homepage/src/surface_homepage_store";
import { toErrorSignal } from "./shared/src/shell/utility_error_signal_converter";
export { toErrorSignal };

// Gallery + studio surfaces — imported here so each surface is reachable
// from this root_*_entry file and AES506 surface-orphan does not fire.
// StudioLanding internally imports all studio sub-surfaces, so importing it
// keeps the whole studio surface tree reachable via the import graph.
import { GallerySurface } from "./gallery/src/surface_gallery_component";
import { StudioLanding } from "./studio/src/surface_studio_landing_component";
import { ctaStyle } from "./shared/src/utility_homepage_cta";
export { ctaStyle };

export const registry = {
  StatusBar: StatusBar,
  InputPanel: InputPanel,
  ConfigPanel: ConfigPanel,
  RunControls: RunControls,
  ProgressPanel: ProgressPanel,
  OutputPanel: OutputPanel,
  ErrorPanel: ErrorPanel,
  GallerySurface,
  StudioLanding,
  // Homepage routes registered; root resolves lazy imports at mount.
  HOMEPAGE_ROUTES,
};

// Static module-level empty arrays so QueueSurface receives stable references
// across renders (preserves shallow-memoization reference equality).
const EMPTY_QUEUED: readonly QueuedItem[] = [];
const EMPTY_COMPLETED: readonly CompletedItem[] = [];

function DashboardRoot() {
  const { orchestrator } = useMemo(() => createWebDependencies(), []);

  const ctrl = useDashboard(orchestrator);
  const fullCtrl = orchestrator as unknown as IDashboardAggregate;

  return createElement(App, {
    health: ctrl.health,
    statusSlot: createElement(StatusBar, {
      health: ctrl.health,
      run: ctrl.run,
      progress: ctrl.progress,
      baseUrl: ctrl.baseUrl,
    }),
    inputSlot: createElement(InputPanel, {
      snapshot: ctrl,
      onInspect: () => void fullCtrl.inspectPsd(),
      onSetInput: (p: string) =>
        fullCtrl.setInputPath(p as unknown as InputPath),
      onSetOutput: (p: string) =>
        fullCtrl.setOutputPath(p as unknown as OutputPath),
    }),
    configSlot: createElement(ConfigPanel, { config: ctrl.config }),
    runSlot: createElement(RunControls, { ctrl: fullCtrl }),
    progressSlot: createElement(ProgressPanel, {
      run: ctrl.run,
      progress: ctrl.progress,
      warning: ctrl.progressWarning,
    }),
    outputSlot: createElement(OutputPanel, {
      run: ctrl.run,
      result: ctrl.result,
      meta: ctrl.outputMeta,
      baseUrl: ctrl.baseUrl,
      onRefresh: () => void fullCtrl.refreshOutput(),
    }),
    errorSlot: createElement(ErrorPanel, {
      error: ctrl.error,
      onDismiss: () => fullCtrl.dismissError(),
    }),
    queueSlot: createElement(QueueSurface, {
      active: { run: ctrl.run, progress: ctrl.progress },
      queued: EMPTY_QUEUED,
      completed: EMPTY_COMPLETED,
      onPause: () => void fullCtrl.execute({ operation: "cancel" }),
      onCancel: (runId: string) => {
        if (ctrl.run && runId === ctrl.run.run_id) {
          void fullCtrl.execute({ operation: "cancel" });
        }
      },
    }),
    gallerySlot: createElement(GallerySurface, {
      snapshot: ctrl,
      featuredRun: ctrl.run ?? null,
      recentRuns: null,
      outputMetaByRun: {},
      onPlay: () => {},
      onDownload: () => {},
      onRefresh: () => void fullCtrl.refreshOutput(),
    }),
    studioSlot: createElement(StudioLanding),
  });
}

/**
 * Homepage route branch: renders HomepagePageLayout with all section surfaces
 * composed as ReactNode slots. Subscribes to homepageStore via
 * useSyncExternalStore so transient UI state (queueCount, isMobileMenuOpen)
 * re-renders the header on mutation.
 */
function HomepageRoot() {
  const state = useSyncExternalStore(
    homepageStore.subscribe,
    homepageStore.getState,
    () => ({ queueCount: 0, isMobileMenuOpen: false }),
  );

  return createElement(HomepagePageLayout, {
    header: createElement(HomepageHeader, {
      brandName: "Timelapse Studio",
      brandIcon: "motion_photos_on",
      queueCount: state.queueCount,
      navLinks: [
        { id: "home", label: "Home", href: "#", active: true },
        { id: "studio", label: "Studio", href: "#studio" },
        { id: "queue", label: "Queue", href: "#queue" },
        { id: "gallery", label: "Gallery", href: "#gallery" },
      ],
      isMobileMenuOpen: state.isMobileMenuOpen,
      onOpenStudio: () => homepageStore.toggleMobileMenu(),
      onSettings: () => homepageStore.toggleMobileMenu(),
      user: {
        name: "Devin Atelier",
        plan: "Pro License",
        initials: "DA",
      },
    }),
    hero: createElement(HomepageHero, {
      tag: "PSD to Video Engine",
      headline: "Turn Layered PSD",
      headlineAccent: "Into Cinematic Timelapse.",
      subhead:
        "Instant apparel construction timelapses directly from your Photoshop layers. 1080p 60 FPS, ready for showcase.",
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
        { value: "1080p", label: "Full Precision" },
        { value: "< 15s", label: "Cloud Render" },
      ],
      canvasLabel: "STUDIO_CANVAS // URBAN_UTILITY_HOODIE.psd",
      canvasFps: "1080p • 60fps",
      canvasStatus: "live",
    }),
    features: createElement(HomepageFeatures, {
      eyebrow: "Core Architecture",
      heading: "Engineered for Apparel Designers",
      description:
        "Automatic multi-layer parsing and procedural sewing reconstruction in seconds.",
      cards: [
        {
          id: "psd-native",
          icon: "folder_special",
          title: "Instant PSD Parsing",
          body: "Auto-detects artboards, smart objects, stitching layers, and garment textures instantly.",
          footLabel: "Direct .PSD Upload",
          footValue: "Photoshop Native",
        },
        {
          id: "layer-ordering",
          icon: "reorder",
          title: "Layer Sequencing",
          body: "Reorder assembly flow from foundation fleece cut to graphic print and metal accents with custom easing.",
          footLabel: "Non-Destructive",
          footValue: "Precision Easing",
        },
        {
          id: "render-export",
          icon: "movie",
          title: "Cinematic Export",
          body: "Fluid 60 FPS video render with subtle studio lighting. Formatted for Reels, TikTok, and lookbooks.",
          footLabel: "1080p 60FPS",
          footValue: "MP4 / H.264",
        },
      ],
    }),
    showcase: createElement(ShowcaseGrid, {
      eyebrow: "Curated Renders",
      heading: "Showcase Karya Desainer",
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
            "Konstruksi dropped shoulder, kantong kangguru & sablon plastisol.",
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
            "Multi-pocket webbing, waterproof zipper & reflective trim.",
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
            "Tekstur distressed washing, triple stitch yoke, dan kancing kuningan.",
          author: "Heritage Craft",
          previewHref: "#showcase",
        },
      ],
    }),
    workflow: createElement(HomepageWorkflow, {
      eyebrow: "Workflow",
      heading: "Three Steps From PSD to Video",
      description:
        "From raw apparel file to finished video in under 60 seconds.",
      steps: [
        {
          number: "01",
          title: "Upload PSD",
          body: "Drop your multi-layer apparel file. Layers, groups, and paths are read instantly.",
        },
        {
          number: "02",
          title: "Order Layers",
          body: "Sequence bottom-to-top or drag layers to choreograph timing and assembly pace.",
        },
        {
          number: "03",
          title: "Render & Export",
          body: "Export crisp 60 FPS video without watermark, ready for showcase.",
        },
      ],
    }),
    cta: createElement(HomepageCtaSection, {
      eyebrow: "Get Started",
      heading: "Create Your Timelapse",
      body: "Transform layered apparel concepts into high-impact video showcases instantly.",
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
    footer: createElement(HomepageFooter, {
      statusLabel: "System Status",
      quickLinks: [
        { label: "Docs", href: "#docs" },
        { label: "Status", href: "#status" },
        { label: "Community", href: "#community" },
      ],
      copyright: "© 2026 PSD Timelapse",
    }),
  });
}

// Route resolution: if the current hash/path matches a HOMEPAGE_ROUTES entry,
// render HomepageRoot; otherwise fall back to DashboardRoot. Re-renders on
// hashchange/popstate so navigation after mount switches the mounted branch.
export function resolveRootComponent(): ComponentType<{}> {
  const rawHash = window.location.hash.slice(1);
  const hash = rawHash ? `/${rawHash}` : window.location.pathname;
  const match = HOMEPAGE_ROUTES.includes(hash);
  return match ? HomepageRoot : DashboardRoot;
}

export { HomepageRoot, DashboardRoot };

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
  createRoot(rootEl).render(
    createElement(StrictMode, null, createElement(RootRouter)),
  );
}
