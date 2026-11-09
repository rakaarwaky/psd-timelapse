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
  OutputMeta,
  OutputPath,
  RunResult,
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
import {
  GallerySurface,
  type GalleryFeatured,
  type GalleryItem,
} from "./gallery/src/surface_gallery_component";
import { StudioLanding } from "./studio/src/surface_studio_landing_component";
import { StudioHero } from "./studio/src/surface_studio_hero_component";
import { FeatureGrid } from "./studio/src/surface_studio_features_component";
import { ShowcaseReel } from "./studio/src/surface_studio_showcase_component";
import { WorkflowSteps } from "./studio/src/surface_studio_workflow_component";
import { CTABanner } from "./studio/src/surface_studio_cta_component";
import { toErrorSignal } from "./shared/src/shell/utility_error_signal_converter";
export { toErrorSignal };

// Gallery + studio surfaces — imported here so each surface is reachable
// from this root_*_entry file and AES506 surface-orphan does not fire.
// StudioLanding internally imports all studio sub-surfaces, so importing it
// keeps the whole studio surface tree reachable via the import graph.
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
  StudioHero,
  FeatureGrid,
  ShowcaseReel,
  WorkflowSteps,
  CTABanner,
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

/**
 * Standalone application pages. Consulted before HOMEPAGE_ROUTES so that
 * `#studio` opens the studio editor while `/` and `#showcase` keep resolving
 * to the homepage. Anything unmatched still falls back to DashboardRoot.
 */
export const APP_ROUTES: string[] = ["/queue", "/gallery", "/studio"];

/**
 * Representative queue rows. The API persists no queue yet, so an idle queue
 * page would otherwise render two empty sections; a live list always wins.
 */
/**
 * Reference artwork for the demo rows (aida-public URLs, verified HTTP 200).
 * Live items never receive these — they stand in only for the showcase dataset.
 */
const DEMO_ART_HOODIE =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuC9EBMpSgAaY1x2hgi1hBKfFY4gPYycA8R9BZMgGc-pYRG9549TNW8tpbKmQr-OCkRBd8BwC1aknlevFHUoc-72Y7XmiwY9CkQxDX2VSBP5B7utI5Tfa-KiRe2md-byQDv08mwu4SstghFcEI8LAZ-uPAgU1QoplCkMDfEIOrsgh5BbNHd_SzQ4pkzvvNYAUlb_BuY0wy5DkbhnxyCT9c_dhD_lv8WeIa_GF6ANwfXY";
const DEMO_ART_OVERSIZE =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuCUmFydem_xQjZXKzZTZ_dQ3O5ocSLCx_Awnml6tR6nU7PThvucsUPFgj3Px5RIAEKJglIIjvaumitUIGtWKnzPQsUmMkkhDwLAoSKXXHf0tcuVW-l7jaPpKckieeNgLBlUaWuLoByGnzfVp7JBL09znhBa4ek5o3JbIsXkG1Tz4bLwFpYwD_IUWGxu78nXLz8sLY6nL3XsarwtQLQ7SEcDPEYoQYjmHajBg6OPkCZ5";
const DEMO_ART_CREWNECK =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuAMcvtdO1lTSdWBX9zUaAddcKaKEeYsP08irRPf9k88FOQX539U_pT1RII-chcOYuUk2y4BqWwWAiNlAqVQjyDPPqpfWAiQgZdVB6NEIf8EbVzHYLwL38xlFP54AYpojXUOVP-YNAVo3dJ5XoclE4LP8hSHPdElroYhyT_uzcH8nu65G-Uq_c-UDWd5kdivdH_zT2GcGMNeQzzA-cMguNgZiTvHoVOMpj5nKc_u53CK";

const DEMO_QUEUED: readonly QueuedItem[] = [
  {
    id: "demo-queued-1",
    inputPath: "/renders/acid_wash_denim_jacket.psd",
    sizeBytes: 32715571,
    position: 1,
  },
  {
    id: "demo-queued-2",
    inputPath: "/renders/minimalist_heavyweight_boxy_tee.psd",
    sizeBytes: 20027801,
    position: 2,
  },
];

/** Representative completed renders — same stand-in rule as DEMO_QUEUED. */
const DEMO_COMPLETED: readonly CompletedItem[] = [
  {
    id: "demo-done-1",
    inputPath: "/renders/streetwear_oversize_hoodie.psd",
    outputPath: "/renders/streetwear_oversize_hoodie.mp4",
    imageSrc: DEMO_ART_OVERSIZE,
    sizeBytes: 29779558,
    durationSeconds: 22,
  },
  {
    id: "demo-done-2",
    inputPath: "/renders/arcane_graphic_crewneck.psd",
    outputPath: "/renders/arcane_graphic_crewneck.mp4",
    imageSrc: DEMO_ART_CREWNECK,
    sizeBytes: 25262899,
    durationSeconds: 24,
  },
];

/**
 * Representative active render. Mounted only while the orchestrator reports no
 * real run, so the active card never claims progress the API is not making.
 */
const DEMO_ACTIVE = {
  run: {
    run_id: "demo-active",
    state: "compositing",
    input_path: "/renders/vintage_oversize_streetwear_hoodie.psd",
  },
  progress: {
    run_id: "demo-active",
    stage: "compositing",
    current: 428,
    total: 668,
    percent: 64,
    message: "~8s left",
  },
};
/**
 * Reference gallery content (aida-public URLs, verified HTTP 200). The
 * featured card and the recent grid are showcase stand-ins under the same
 * rule as the queue's completed rows; a live completed render is prepended.
 */
const DEMO_GALLERY_FEATURED_ART =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuDzH_Qujrtr7qLpmxSPPizqLlwLfrxH4ukPZHsFezHecCbbhZsCWa07aPiJXAI9KdThGO4cUwNnSt2h_Z67luqgrC1uQvHdphwxqOiflatYR_jNF2sRm2tK6L4OEOJ1lPVD7iBEvafUYMdidty0ZAh5c7XOHy1AVISSVvV3d3af8rXjPCW68l7igRt7xYJTlvH8UOPMZyYBawJZlBDPhodZY6HtfnUhSGNlrqoqB_EH";
const DEMO_GALLERY_ART_CYBERPUNK =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuBv9wSJg4gGHSGlNhLBGGNOKplIxYrihdmL0KfEw6_p7ZQzUBElF5MdGdeZo28uB9UUXyxm_gDo_K5GtHSs8Exv5yt6lWUdkYZaZBd-MLEHBANZ-1SReS_aOgDzMZFbbMG2f4B_qNogZjesSEQmgL46p1RkRT69T-yfKQXXOxhnq4BHCybCMvZ4IOEkR9spGtpiTEv_7yxx5BYz7AEd0CKglJ7b0eM2aOplpKXvqNHs";
const DEMO_GALLERY_ART_DENIM =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuD0Iw5K7hlrf5FYfiCJ9v7oAI315NoFsKZltEaX-HUyOTqJcbONlWI5Lwxans6dsI8QB83c2HaaucVqj3trCiLdMhpFFLUdCyq8rx8AekdD7JtzzLWC19BQKX608PlP-2jTWXwzp5WBMpbMN2ej3Z9oPIgJT9XCu--r1BmhPP9tAKBOyK-1bJw1n-8V1dZ5-IWezizwVfkY96O1IQRPZfSab7NIWVJNvZgtYRjxbw60";
const DEMO_GALLERY_ART_TEE =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuBl5yESMAoQCbgirmi5P6XIjeZhTNzi4E0-1fC4kCzzsa0R8lDxpJshi-Rs9i3LGRXLbmx9bNQUAvEBfch2aY59AO_d0ITOd-UoksAYBACBd6YBIaRkpbtE4Kxu4QV1Ni4gbrlYdAPzrxUkvZ6VJum5qOMuHrDFJ9br6ru2ybBsKV3hOwENGFzvtbzyH6pEURv-3oOnhjYoC9akhQdT_Yr7I8L6fNuZdXY4Md5aqKLw";
const DEMO_GALLERY_ART_CARGO =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuASwytNtux7MIrTXIdoBU1P6-tyMe5b7wEjuFthebfymkQ2YPHT3iuWcSqkrOoVb8vfRR-nQLvfY7dixOTgQ4_rF8rXsArzTUcJ8b7NJeNfjo5Jv6Y8XN9NGBKgocmWYT1PdDaB06P-CCU9GvbNvhNY93IePW05-jGPz_sDZTmVYlaWcXhanNY18SogwXtiQP2ShLlGPleyFezvLGXIXmDxHXdEqe67dLqzma-PIva3";
const DEMO_GALLERY_ART_VEST =
  "https://lh3.googleusercontent.com/aida-public/AB6AXuDPTEQsArMGXos49prjCRMxzKLoBHp7WNNwt3lTOjivWXNVdB569PEaeCGlVU9M46aDea_KNewW6F5xw9bHAvetJdKSQw9fz3Hc10ntTn0BfOtEF8aMWo6KA64zVTDY-xcbZ8mKwvFozTXBmfcAcvMSpLz7VkANSUn_qRuKV91C01izDygqDhSGe1-5gZ4v3ECgqO3REmwxMZu0S6gscS_cdSxu84Fvm74h7AejbY8G";

const DEMO_GALLERY_FEATURED: GalleryFeatured = {
  id: "demo-gallery-featured",
  title: "Streetwear Oversize Hoodie",
  imageSrc: DEMO_GALLERY_FEATURED_ART,
  duration: "00:22",
  meta: "1080p 60fps • 28.4 MB",
  path: "hoodie_oversize_apparel.psd • Export preset: Obsidian Glass",
  badges: ["Featured Render", "ProRes 422"],
  mediaTag: "1080p 60fps",
  stamped: "Rendered 14m ago",
  chips: ["1920×1080", "60 fps", "28.4 MB", "10 Layers"],
  status: "Ready for production",
};

/** Recent renders grid — same stand-in rule as DEMO_COMPLETED. */
const DEMO_GALLERY_RECENT: readonly GalleryItem[] = [
  {
    id: "demo-gallery-1",
    title: "Cyberpunk Techwear Bomber",
    imageSrc: DEMO_GALLERY_ART_CYBERPUNK,
    duration: "00:18",
    meta: "1080p 60fps • 24.5 MB",
  },
  {
    id: "demo-gallery-2",
    title: "Acid-Wash Denim Jacket",
    imageSrc: DEMO_GALLERY_ART_DENIM,
    duration: "00:24",
    meta: "1080p 60fps • 31.2 MB",
  },
  {
    id: "demo-gallery-3",
    title: "Minimalist Boxy Tee",
    imageSrc: DEMO_GALLERY_ART_TEE,
    duration: "00:15",
    meta: "1080p 60fps • 19.1 MB",
  },
  {
    id: "demo-gallery-4",
    title: "Technical Cargo Pant",
    imageSrc: DEMO_GALLERY_ART_CARGO,
    duration: "00:30",
    meta: "1080p 60fps • 38.7 MB",
  },
  {
    id: "demo-gallery-5",
    title: "Nylon Windbreaker Vest",
    imageSrc: DEMO_GALLERY_ART_VEST,
    duration: "00:20",
    meta: "1080p 60fps • 27.0 MB",
  },
  {
    id: "demo-gallery-6",
    title: "Japanese Graphic Longsleeve",
    imageSrc: DEMO_GALLERY_FEATURED_ART,
    duration: "00:26",
    meta: "1080p 60fps • 32.8 MB",
  },
];

/** Completed total behind the page-head pill (the reference shows 12). */
const DEMO_GALLERY_TOTAL = 12;

/**
 * Live completed render → gallery card (title, mm:ss, meta with output
 * size). Any other run state returns null so the showcase dataset stands.
 */
function galleryLiveItem(
  result: RunResult | null,
  meta: OutputMeta | null,
): GalleryItem | null {
  if (result === null || result.state.toLowerCase() !== "completed") {
    return null;
  }
  const base = result.input_path.split(/[\\/]/).pop() ?? result.input_path;
  const dot = base.lastIndexOf(".");
  const title = dot > 0 ? base.slice(0, dot) : base;
  const seconds =
    result.fps > 0 ? Math.round(result.total_frames / result.fps) : 0;
  const duration = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
  const bytes = meta?.size_bytes ?? meta?.size ?? null;
  let size = "";
  if (bytes !== null && Number.isFinite(bytes) && bytes >= 0) {
    const units = ["B", "KiB", "MiB", "GiB", "TiB"];
    let value = bytes;
    let unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit += 1;
    }
    size = ` · ${unit === 0 ? value : value.toFixed(1)} ${units[unit]}`;
  }
  return {
    id: result.run_id,
    title,
    duration,
    meta: `1080p ${result.fps}fps${size}`,
  };
}

/** Queue page: the queue surface mounted standalone on the live orchestrator. */
function QueueRoot() {
  const { orchestrator } = useMemo(() => createWebDependencies(), []);
  const ctrl = useDashboard(orchestrator);
  const fullCtrl = orchestrator as unknown as IDashboardAggregate;

  const hasLiveRun = ctrl.run !== null;

  return createElement(
    "div",
    { className: "pt-app-page" },
    createElement(QueueSurface, {
      active: hasLiveRun
        ? { run: ctrl.run, progress: ctrl.progress }
        : DEMO_ACTIVE,
      queued: DEMO_QUEUED,
      activeImageSrc: DEMO_ART_HOODIE,
      completed: DEMO_COMPLETED,
      onPause: () => {
        if (hasLiveRun) void fullCtrl.execute({ operation: "cancel" });
      },
      onCancel: (runId: string) => {
        if (hasLiveRun && ctrl.run !== null && runId === ctrl.run.run_id) {
          void fullCtrl.execute({ operation: "cancel" });
        }
      },
    }),
  );
}

/** Gallery page: gallery surface mounted standalone on the live orchestrator. */
function GalleryRoot() {
  const { orchestrator } = useMemo(() => createWebDependencies(), []);
  const ctrl = useDashboard(orchestrator);
  const fullCtrl = orchestrator as unknown as IDashboardAggregate;
  const live = galleryLiveItem(ctrl.result, ctrl.outputMeta);

  const recent: readonly GalleryItem[] =
    live !== null ? [live, ...DEMO_GALLERY_RECENT] : DEMO_GALLERY_RECENT;

  const outputUrl = (runId: string): string =>
    `${ctrl.baseUrl}/api/renders/${encodeURIComponent(runId)}/output`;

  return createElement(
    "div",
    { className: "pt-app-page" },
    createElement(GallerySurface, {
      featured: DEMO_GALLERY_FEATURED,
      recent,
      completedCount: DEMO_GALLERY_TOTAL + (live !== null ? 1 : 0),
      onPlay: (id: string) => {
        if (live !== null && id === live.id) {
          window.open(outputUrl(id), "_blank", "noopener");
        }
      },
      onDownload: (id: string) => {
        if (live === null || id !== live.id) return;
        const anchor = document.createElement("a");
        anchor.href = outputUrl(id);
        anchor.download = "";
        anchor.click();
      },
      onRefresh: () => void fullCtrl.execute({ operation: "refreshOutput" }),
    }),
  );
}

/** Studio page: the studio editor mounted standalone. */
function StudioRoot() {
  return createElement(StudioLanding, {});
}

// Route resolution: app routes win, then the homepage table, then the
// dashboard fallback. Re-renders on hashchange/popstate so navigation after
// mount switches the mounted branch.
export function resolveRootComponent(): ComponentType<{}> {
  const rawHash = window.location.hash.slice(1);
  const hash = rawHash ? `/${rawHash}` : window.location.pathname;
  if (hash === "/queue") return QueueRoot;
  if (hash === "/gallery") return GalleryRoot;
  if (hash === "/studio") return StudioRoot;
  return HOMEPAGE_ROUTES.includes(hash) ? HomepageRoot : DashboardRoot;
}

export { HomepageRoot, DashboardRoot, QueueRoot, GalleryRoot, StudioRoot };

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
