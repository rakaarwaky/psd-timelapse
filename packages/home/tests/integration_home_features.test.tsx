import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomeFeatures } from "../src/surface_home_features_layout";
import type { HomeFeatureCard } from "../src/surface_home_feature_card_component";

const cards: HomeFeatureCard[] = [
  {
    id: "psd-native",
    icon: "motion_photos_on",
    title: "Native .PSD Upload",
    body: "Open layered Photoshop documents directly.",
    footLabel: "Direct .PSD Upload",
    footValue: "Photoshop Native",
  },
  {
    id: "layer-ordering",
    icon: "layers",
    title: "Smart Layer Ordering",
    body: "Reorder layers non-destructively before export.",
    footLabel: "Layer Control",
    footValue: "Non-destructive",
  },
  {
    id: "render-export",
    icon: "play_arrow",
    title: "Render & Export",
    body: "Encode to MP4 with H.264 and custom presets.",
    footLabel: "Render Target",
    footValue: "MP4 H.264",
  },
];

function renderFeatures() {
  render(
    <HomeFeatures
      eyebrow="Core Architecture"
      heading="Engineered for Apparel Designers"
      description="Three core capabilities power the PSD to MP4 pipeline."
      cards={cards}
    />,
  );
}

describe("HomeFeatures integration", () => {
  it("renders eyebrow, heading, and description", () => {
    renderFeatures();
    expect(screen.getByText("Core Architecture")).toBeInTheDocument();
    expect(
      screen.getByText("Engineered for Apparel Designers"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Three core capabilities power the PSD to MP4 pipeline.",
      ),
    ).toBeInTheDocument();
  });

  it("composes all 3 feature cards", () => {
    renderFeatures();
    expect(screen.getByText("Native .PSD Upload")).toBeInTheDocument();
    expect(screen.getByText("Smart Layer Ordering")).toBeInTheDocument();
    expect(screen.getByText("Render & Export")).toBeInTheDocument();
    expect(screen.getAllByRole("article")).toHaveLength(3);
  });

  it("renders foot label and value on each card", () => {
    renderFeatures();
    expect(screen.getByText("Direct .PSD Upload")).toBeInTheDocument();
    expect(screen.getByText("Photoshop Native")).toBeInTheDocument();
    expect(screen.getByText("Layer Control")).toBeInTheDocument();
    expect(screen.getByText("Non-destructive")).toBeInTheDocument();
    expect(screen.getByText("Render Target")).toBeInTheDocument();
    expect(screen.getByText("MP4 H.264")).toBeInTheDocument();
  });

  it("uses pt-grid class on the features section", () => {
    renderFeatures();
    const heading = screen.getByText("Engineered for Apparel Designers");
    const section = heading.closest("section");
    expect(section).not.toBeNull();
    expect(section).toHaveClass("pt-grid");
  });

  it("renders no article cards when cards array is empty", () => {
    render(
      <HomeFeatures
        eyebrow="Core Architecture"
        heading="Engineered for Apparel Designers"
        description="Three core capabilities power the PSD to MP4 pipeline."
        cards={[]}
      />,
    );
    expect(screen.queryAllByRole("article")).toHaveLength(0);
    expect(
      screen.getByText("Engineered for Apparel Designers"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Three core capabilities power the PSD to MP4 pipeline.",
      ),
    ).toBeInTheDocument();
  });
});
