/**
 * Integration category (AES704): root route branch selection — verifies the
 * homepage route (matching HOMEPAGE_ROUTES hash) mounts HomepageRoot with all
 * section slots, non-matching hash falls back to DashboardRoot, and the
 * dashboard route is unchanged. Also covers store→header prop wiring
 * (queueCount badge, onOpenStudio/onSettings handlers).
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, beforeEach, afterEach } from "vitest";

import { HomepageRoot, resolveRootComponent } from "../root_web_main_entry";
import { homepageStore } from "../homepage/src/surface_homepage_store";

const setHash = (hash: string) => {
  Object.defineProperty(window, "location", {
    value: { hash, pathname: "/" },
    configurable: true,
  });
};

beforeEach(() => {
  homepageStore.reset();
});

afterEach(() => {
  homepageStore.reset();
});

describe("root route branch selection", () => {
  it("matching hash renders HomepageRoot (page layout mounts all section slots)", () => {
    setHash("#studio");
    expect(resolveRootComponent()).toBe(HomepageRoot);

    const { container } = render(<HomepageRoot />);
    expect(container.querySelector("main")).toBeInTheDocument();
    expect(screen.getByText("PSD Timelapse")).toBeInTheDocument();
    expect(screen.getByText("PSD to MP4 in")).toBeInTheDocument();
    expect(screen.getByText("Core Architecture")).toBeInTheDocument();
    expect(screen.getByText("Curated Renders")).toBeInTheDocument();
    expect(screen.getByText("Workflow")).toBeInTheDocument();
    expect(screen.getByText("Get Started")).toBeInTheDocument();
    expect(screen.getByText("System Status")).toBeInTheDocument();
  });

  it("non-matching hash/pathname renders DashboardRoot", () => {
    setHash("#unknown");
    expect(resolveRootComponent()).not.toBe(HomepageRoot);
  });

  it("root pathname / matches the / route", () => {
    setHash("");
    expect(resolveRootComponent()).toBe(HomepageRoot);
  });
});

describe("store → header prop wiring", () => {
  it("renders queueCount badge when store queueCount > 0", () => {
    setHash("#studio");
    homepageStore.setQueueCount(2);
    render(<HomepageRoot />);
    expect(screen.getByLabelText("2 items in queue")).toBeInTheDocument();
  });

  it("does not render queue badge when store queueCount is 0", () => {
    setHash("#studio");
    render(<HomepageRoot />);
    expect(screen.queryByLabelText(/items in queue/)).not.toBeInTheDocument();
  });

  it("wires onOpenStudio and onSettings to store toggleMobileMenu", () => {
    setHash("#studio");
    render(<HomepageRoot />);
    expect(screen.getByRole("button", { name: "Open Studio" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Settings" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Open Studio" }));
    expect(homepageStore.getState().isMobileMenuOpen).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Settings" }));
    expect(homepageStore.getState().isMobileMenuOpen).toBe(false);
  });
});
