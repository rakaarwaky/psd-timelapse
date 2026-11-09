/**
 * Integration category (AES704): root route branch selection — verifies the
 * homepage route (matching HOMEPAGE_ROUTES hash) mounts HomepageRoot with all
 * section slots, non-matching hash falls back to DashboardRoot, and the
 * dashboard route is unchanged. Also covers store→header prop wiring
 * (queueCount badge, onOpenStudio/onSettings handlers) and store→DOM re-render
 * sync via useSyncExternalStore.
 */

import { render, screen, fireEvent, act } from "@testing-library/react";
import { describe, expect, it, beforeEach, afterEach } from "vitest";

import {
  HomepageRoot,
  DashboardRoot,
  QueueRoot,
  GalleryRoot,
  StudioRoot,
  resolveRootComponent,
} from "../root_web_main_entry";
import { homepageStore } from "../homepage/src/surface_homepage_store";

const setHash = (hash: string) => {
  Object.defineProperty(window, "location", {
    value: { hash, pathname: "/" },
    configurable: true,
  });
};

const setPathname = (pathname: string) => {
  Object.defineProperty(window, "location", {
    value: { hash: "", pathname },
    configurable: true,
  });
};

function resetStore() {
  homepageStore.setQueueCount(0);
  if (homepageStore.getState().isMobileMenuOpen) {
    homepageStore.toggleMobileMenu();
  }
}

beforeEach(() => {
  resetStore();
});

afterEach(() => {
  resetStore();
});

describe("root route branch selection", () => {
  it("matching hash renders HomepageRoot (page layout mounts all section slots)", () => {
    setHash("#showcase");
    expect(resolveRootComponent()).toBe(HomepageRoot);

    const { container } = render(<HomepageRoot />);
    expect(container.querySelector("main")).toBeInTheDocument();
    expect(screen.getByText("Timelapse Studio")).toBeInTheDocument();
    expect(screen.getByText("Turn Layered PSD")).toBeInTheDocument();
    expect(screen.getByText("Core Architecture")).toBeInTheDocument();
    expect(screen.getByText("Curated Renders")).toBeInTheDocument();
    expect(screen.getByText("Workflow")).toBeInTheDocument();
    expect(screen.getByText("Get Started")).toBeInTheDocument();
    expect(screen.getByText("System Status")).toBeInTheDocument();
  });

  it("non-matching hash/pathname renders DashboardRoot (positive assertion)", () => {
    setHash("#unknown");
    expect(resolveRootComponent()).toBe(DashboardRoot);
  });

  it("hash with leading slash (//studio after slice(1)) renders DashboardRoot", () => {
    setHash("#/studio");
    expect(resolveRootComponent()).toBe(DashboardRoot);
  });

  it("empty hash with non-root pathname renders DashboardRoot", () => {
    setPathname("/not-a-route");
    expect(resolveRootComponent()).toBe(DashboardRoot);
  });

  it("root pathname / matches the / route", () => {
    setHash("");
    expect(resolveRootComponent()).toBe(HomepageRoot);
  });

  it("case-sensitive hash #STUDIO renders DashboardRoot (not HomepageRoot)", () => {
    setHash("#STUDIO");
    expect(resolveRootComponent()).toBe(DashboardRoot);
  });

  it("unusual hash resolves without throwing", () => {
    setHash("#!@#$%");
    expect(() => resolveRootComponent()).not.toThrow();
    expect(resolveRootComponent()).toBe(DashboardRoot);
  });
});

describe("app route branch selection", () => {
  it("app hashes resolve to their application pages", () => {
    setHash("#queue");
    expect(resolveRootComponent()).toBe(QueueRoot);
    setHash("#gallery");
    expect(resolveRootComponent()).toBe(GalleryRoot);
    setHash("#studio");
    expect(resolveRootComponent()).toBe(StudioRoot);
  });

  it("an app pathname resolves to its application page", () => {
    setPathname("/gallery");
    expect(resolveRootComponent()).toBe(GalleryRoot);
  });

  it("the homepage still owns its own routes", () => {
    setHash("#showcase");
    expect(resolveRootComponent()).toBe(HomepageRoot);
    setHash("");
    expect(resolveRootComponent()).toBe(HomepageRoot);
  });
});

describe("store → header prop wiring", () => {
  it("renders queueCount badge when store queueCount > 0", () => {
    setHash("#showcase");
    homepageStore.setQueueCount(2);
    const { container } = render(<HomepageRoot />);
    expect(container.querySelector(".queue-badge")).toBeInTheDocument();
  });

  it("does not render queue badge when store queueCount is 0", () => {
    setHash("#showcase");
    const { container } = render(<HomepageRoot />);
    expect(container.querySelector(".queue-badge")).not.toBeInTheDocument();
  });

  it("wires onOpenStudio and onSettings to store toggleMobileMenu", () => {
    setHash("#showcase");
    act(() => {
      render(<HomepageRoot />);
    });
    expect(
      screen.getByRole("button", { name: "Buka Studio" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Settings" }),
    ).toBeInTheDocument();
    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "Buka Studio" }));
    });
    expect(homepageStore.getState().isMobileMenuOpen).toBe(true);
    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "Settings" }));
    });
    expect(homepageStore.getState().isMobileMenuOpen).toBe(false);
  });
});

describe("store → DOM re-render sync", () => {
  it("toggling mobile menu updates the header data attribute", () => {
    setHash("#showcase");
    const { container } = render(<HomepageRoot />);
    const header = container.querySelector("[data-mobile-menu]");
    expect(header).toHaveAttribute("data-mobile-menu", "closed");

    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "Buka Studio" }));
    });
    expect(header).toHaveAttribute("data-mobile-menu", "open");
    expect(homepageStore.getState().isMobileMenuOpen).toBe(true);

    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "Settings" }));
    });
    expect(header).toHaveAttribute("data-mobile-menu", "closed");
    expect(homepageStore.getState().isMobileMenuOpen).toBe(false);
  });
});
