/**
 * Web UI composition root (AES root layer).
 *
 * Hash-based routing for 4 standalone pages: Home (/), Studio (#studio),
 * Queue (#queue), Gallery (#gallery). All pages share one reusable header
 * (HeaderMenu). The Home page additionally renders the shared hero
 * (HeaderMenuHero) from header/.
 *
 * Auth (added): a bearer token issued by ``POST /api/auth/login`` is stored
 * in sessionStorage. Queue/Studio/Gallery are gated behind it — a logged-out
 * user is redirected to Home, which shows a LoginSurface. Home stays open to
 * all. The header shows "Log in" when logged out and a user profile chip +
 * "Log out" when logged in. Logout clears the token and returns to Home.
 */

import {
  Fragment,
  StrictMode,
  createElement,
  useState,
  useEffect,
  useSyncExternalStore,
} from "react";
import { createRoot } from "react-dom/client";
import type { ComponentType } from "react";

import { createWebDependencies } from "./root_web_container.js";
import { ClientProvider } from "./shell/src/surface_client_hook.js";
import {
  clearSessionToken,
  hasSessionToken,
} from "./shared/src/common/utility_auth_session.js";
import {
  login,
} from "./root_web_container_entry.js";

// Home surfaces
import { HomeHero } from "./home/src/surface_home_hero_view";
import { HomeFeatures } from "./home/src/surface_home_features_layout";
import { ShowcaseGrid } from "./home/src/surface_home_showcase_grid_component";
import { HomeWorkflow } from "./home/src/surface_home_workflow_view";
import { HomeCtaSection } from "./home/src/surface_home_cta_section_component";
import { HomePageLayout } from "./home/src/surface_home_page_layout";
import { HOME_ROUTES } from "./home/src/surface_home_router";
import { homeStore } from "./home/src/surface_home_store";

// Shared header (single source of truth for all pages); the shared hero import
// below is used only by the Home page (Queue, Gallery, and Studio are hero-less).
import { HeaderMenu } from "./header/src/index";

// Shared footer (single source of truth for all pages)
import { Footer } from "./footer/src/index";

// Shared shell layout (AES506 orphan compliance: shell surface imported by root)
import { ShellLayout } from "./shell/src/surface_shell_layout";

// Login surface
import { LoginSurface } from "./auth/src/index";

// Smart containers (extracted to keep this entry file under AES301).
import {
  QueueContainer,
} from "./root_web_queue_container.js";
import {
  StudioContainer,
} from "./root_web_studio_container.js";
import {
  GalleryContainer,
} from "./root_web_gallery_container.js";

// Shared header re-exported for AES506 surface-orphan compliance.
export { HeaderMenu };

// Shared footer re-exported for AES506 surface-orphan compliance.
export { Footer };

// ---------------------------------------------------------------------------
// Home
// ---------------------------------------------------------------------------

/** Gated route the user requested while logged out; completed by handleLogin
 * so authentication returns the user to the page they asked for. */
let pendingGatedRoute: string | null = null;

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
    () => ({ queueCount: 0, isMobileMenuOpen: false, loginOpen: false }),
  );

  const loggedIn = hasSessionToken();
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loginLoading, setLoginLoading] = useState(false);

  const closeLoginPrompt = () => {
    homeStore.setLoginOpen(false);
    setLoginError(null);
  };

  // Escape closes the login modal while it is open; Tab is trapped inside it
  // so keyboard focus never escapes the dialog.
  useEffect(() => {
    if (!state.loginOpen || loggedIn) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        closeLoginPrompt();
        return;
      }
      if (event.key !== "Tab") return;
      const modal = document.querySelector<HTMLElement>(".pt-login-modal");
      if (!modal) return;
      const focusable = Array.from(
        modal.querySelectorAll<HTMLElement>(
          "button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex='-1'])",
        ),
      );
      if (focusable.length === 0) return;
      const first = focusable[0]!;
      const last = focusable[focusable.length - 1]!;
      const active = document.activeElement;
      if (event.shiftKey && (active === first || !modal.contains(active))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (active === last || !modal.contains(active))) {
        event.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [state.loginOpen, loggedIn]);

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
    // The placeholder profile chip only makes sense for a real session; when
    // logged out the header shows its "Log in" action instead (per the
    // HeaderMenu contract), which reopens the login modal.
    user: loggedIn
      ? {
          name: "Devin Atelier",
          plan: "Pro License",
          initials: "DA",
        }
      : undefined,
    isLoggedIn: loggedIn,
    onLogin: () => {
      homeStore.setLoginOpen(true);
    },
    onLogout: handleLogout,
  });

  const hero = createElement(HomeHero, {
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
    });

  const page = createElement(HomePageLayout, {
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

  // When the login prompt is open and no session exists, render the login
  // modal over the normal home page so the user can authenticate before
  // reaching a gated page. The server's error message (e.g. wrong password)
  // is shown inline inside the modal via the surface's alert slot.
  if (state.loginOpen && !loggedIn) {
    return createElement(
      Fragment,
      null,
      page,
      createElement(
        "div",
        {
          className: "pt-login-overlay",
          role: "presentation",
          onClick: (event) => {
            if (event.target === event.currentTarget) closeLoginPrompt();
          },
        },
        createElement(
          "div",
          {
            className: "pt-login-modal",
            role: "dialog",
            "aria-modal": "true",
            "aria-label": "Log in to continue",
            "data-testid": "login-modal",
          },
          createElement(
            "button",
            {
              type: "button",
              className: "pt-login-close",
              "aria-label": "Close login prompt",
              "data-testid": "login-close",
              onClick: closeLoginPrompt,
            },
            "\u00d7",
          ),
          createElement(LoginSurface, {
            autoFocusUsername: true,
            onLogin: async (credentials) => {
              setLoginLoading(true);
              setLoginError(null);
              try {
                await login(credentials.username, credentials.password);
                setLoginLoading(false);
                handleLogin();
              } catch (err) {
                setLoginLoading(false);
                setLoginError(
                  err instanceof Error && err.message
                    ? err.message
                    : "Could not log in. Check your username and password.",
                );
              }
            },
            error: loginError,
            loading: loginLoading,
            onDismissError: () => setLoginError(null),
          }),
        ),
      ),
    );
  }

  return page;
}

// ---------------------------------------------------------------------------
// App pages — all share HeaderMenu; only Home renders a hero (HeaderMenuHero)
// ---------------------------------------------------------------------------

export const APP_ROUTES: string[] = ["/queue", "/gallery", "/studio"];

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

/** Queue page: ShellLayout wraps shared header + QueueSurface + footer. No hero. */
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
        user: APP_USER,
        isLoggedIn: hasSessionToken(),
        onLogin: () => {
          pendingGatedRoute = "queue";
          window.location.hash = "#";
          homeStore.setLoginOpen(true);
        },
        onLogout: handleLogout,
      }),
      footer: createElement(Footer, APP_FOOTER),
    },
    createElement(QueueContainer),
  );
}

/** Gallery page: ShellLayout wraps shared header + GalleryContainer + footer. No hero. */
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
        user: APP_USER,
        isLoggedIn: hasSessionToken(),
        onLogin: () => {
          pendingGatedRoute = "gallery";
          window.location.hash = "#";
          homeStore.setLoginOpen(true);
        },
        onLogout: handleLogout,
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
        user: APP_USER,
        isLoggedIn: hasSessionToken(),
        onLogin: () => {
          pendingGatedRoute = "studio";
          window.location.hash = "#";
          homeStore.setLoginOpen(true);
        },
        onLogout: handleLogout,
      }),
      footer: createElement(Footer, APP_FOOTER),
    },
    createElement(StudioContainer),
  );
}

/** Clear the session token and return to Home. */
function handleLogout(): void {
  clearSessionToken();
  pendingGatedRoute = null;
  homeStore.setLoginOpen(false);
  window.location.hash = "#";
}

/** Login success handler: store the token (already stored by `login`), close
 * the prompt, and continue to the gated route the user originally requested
 * (Home when the prompt was opened manually). */
function handleLogin(): void {
  homeStore.setLoginOpen(false);
  const target = pendingGatedRoute;
  pendingGatedRoute = null;
  window.location.hash = target ? `#${target}` : "#";
}

// Route resolution: app routes win, then the home table, then the
// home fallback. Re-renders on hashchange/popstate so navigation after
// mount switches the mounted branch.
export function resolveRootComponent(): ComponentType<{}> {
  const rawHash = window.location.hash.slice(1);
  const hash = rawHash ? `/${rawHash}` : window.location.pathname;

  // Route guard: Queue/Studio/Gallery require a session token. A logged-out
  // user is redirected to Home with the login prompt opened, and the intended
  // route is remembered so handleLogin can return them after authenticating.
  // The hash is reset so re-clicking the same nav link re-fires hashchange.
  const gatedRoutes = new Set(["/queue", "/gallery", "/studio"]);
  if (gatedRoutes.has(hash) && !hasSessionToken()) {
    pendingGatedRoute = rawHash || null;
    homeStore.setLoginOpen(true);
    if (rawHash) window.location.hash = "#";
    return HomeRoot;
  }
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
