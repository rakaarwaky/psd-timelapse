/**
 * Unit category (AES704): HomeHero renders from its props alone — no
 * orchestrator, no polling, no timers. One surface, one file.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomeHero } from "../src/surface_home_hero_view";
import type { HomeHeroProps } from "../src/surface_home_hero_view";

describe("HomeHero unit", () => {
  const props: HomeHeroProps = {
    tag: "PSD to Video Engine",
    headline: "Render your layers",
    headlineAccent: "into timelapse",
    subhead: "Static marketing hero with dual CTA and metrics.",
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
    metrics: [
      { value: "60 FPS", label: "Smooth Motion" },
      { value: "4K", label: "Output" },
      { value: "10s", label: "Render Time" },
    ],
    canvasLabel: "STUDIO_CANVAS // URBAN_UTILITY_HOODIE.psd",
    canvasFps: "1080p • 60fps",
    canvasStatus: "live",
  };

  it("renders tag, headline with accent, subhead, dual CTA, and 3 metrics", () => {
    render(<HomeHero {...props} />);

    expect(screen.getByText("PSD to Video Engine")).toBeInTheDocument();
    expect(screen.getByTestId("hero-headline")).toHaveTextContent(
      "Render your layers into timelapse",
    );
    expect(screen.getByText("into timelapse")).toBeInTheDocument();
    expect(
      screen.getByText("Static marketing hero with dual CTA and metrics."),
    ).toBeInTheDocument();

    expect(screen.getByTestId("hero-primary-cta")).toHaveTextContent(
      "Open Studio",
    );
    expect(screen.getByTestId("hero-secondary-cta")).toHaveTextContent(
      "View Showcase",
    );
    expect(screen.getAllByTestId("hero-metric")).toHaveLength(3);
  });

  it("renders canvas label, fps, and status", () => {
    render(<HomeHero {...props} />);

    expect(screen.getByTestId("hero-canvas-label")).toHaveTextContent(
      "STUDIO_CANVAS // URBAN_UTILITY_HOODIE.psd",
    );
    expect(screen.getByTestId("hero-canvas-fps")).toHaveTextContent(
      "1080p • 60fps",
    );
    expect(screen.getByTestId("hero-canvas-status")).toHaveTextContent("live");
  });

  it("renders canvas status idle", () => {
    render(<HomeHero {...props} canvasStatus="idle" />);

    expect(screen.getByTestId("hero-canvas-status")).toHaveTextContent("idle");
  });

  it("renders with empty metrics", () => {
    render(<HomeHero {...props} metrics={[]} />);

    expect(screen.queryAllByTestId("hero-metric")).toHaveLength(0);
  });
});
