/**
 * Acceptance category (AES704): FR-HOME-003 — Open Studio CTA flow.
 * Clicking the primary CTA on the final CTA section navigates to the studio
 * anchor (#studio), satisfying the business requirement that a visitor can
 * open the studio from the landing page. One surface, one file.
 */

import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomeCtaSection } from "../src/surface_home_cta_section_component";
import type { HomeCtaSectionProps } from "../src/surface_home_cta_section_component";
import { homeStore } from "../src/surface_home_store";

describe("AC-001: open studio from the CTA section", () => {
  const props: HomeCtaSectionProps = {
    eyebrow: "Get Started",
    heading: "Create Your Timelapse",
    body: "Upload a PSD, order your layers, and render to MP4.",
    primaryCta: {
      label: "Open Studio",
      icon: "motion_photos_on",
      href: "#studio",
      variant: "white",
    },
    secondaryCta: {
      label: "View Showcase",
      icon: "visibility",
      href: "#showcase",
      variant: "subtle",
    },
  };

  it("renders the CTA section with eyebrow, heading, body, and dual CTA", () => {
    render(<HomeCtaSection {...props} />);

    expect(screen.getByText("Get Started")).toBeInTheDocument();
    expect(screen.getByTestId("cta-heading")).toHaveTextContent(
      "Create Your Timelapse",
    );
    expect(
      screen.getByText("Upload a PSD, order your layers, and render to MP4."),
    ).toBeInTheDocument();
    expect(screen.getByTestId("cta-primary")).toHaveTextContent("Open Studio");
    expect(screen.getByTestId("cta-secondary")).toHaveTextContent(
      "View Showcase",
    );
  });

  it("primary CTA links to #studio", () => {
    homeStore.setQueueCount(0);
    homeStore.toggleMobileMenu();
    expect(homeStore.getState().isMobileMenuOpen).toBe(true);
    homeStore.toggleMobileMenu();

    render(<HomeCtaSection {...props} />);

    const primary = screen.getByTestId("cta-primary");
    expect(primary).toHaveAttribute("href", "#studio");
    expect(primary).toHaveAttribute("role", "button");

    // Clicking must not throw (no router in jsdom; href is the contract).
    // The CTA section is a passive surface: clicking the anchor does not
    // toggle homeStore.isMobileMenuOpen (that handler is wired in
    // HomeRoot's header, not here).
    expect(() => fireEvent.click(primary)).not.toThrow();
    expect(homeStore.getState().isMobileMenuOpen).toBe(false);
  });

  it("secondary CTA links to #showcase", () => {
    render(<HomeCtaSection {...props} />);

    const secondary = screen.getByTestId("cta-secondary");
    expect(secondary).toHaveAttribute("href", "#showcase");
    expect(secondary).toHaveAttribute("role", "button");

    // Clicking must not throw (no router in jsdom; href is the contract).
    expect(() => fireEvent.click(secondary)).not.toThrow();
  });
});
