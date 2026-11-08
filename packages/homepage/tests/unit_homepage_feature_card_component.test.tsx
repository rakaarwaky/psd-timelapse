import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomepageFeatureCard } from "../src/surface_homepage_feature_card_component";
import type {
  HomepageFeatureCard as HomepageFeatureCardData,
} from "../src/surface_homepage_feature_card_component";

interface HomepageFeatureCardProps {
  card: HomepageFeatureCardData;
}

const defaultCard: HomepageFeatureCardData = {
  id: "psd-native",
  icon: "motion_photos_on",
  title: "Native .PSD Upload",
  body: "Open layered Photoshop documents directly — no conversion or flattening.",
  footLabel: "Direct .PSD Upload",
  footValue: "Photoshop Native",
};

function renderCard(props: Partial<HomepageFeatureCardProps> = {}) {
  const card: HomepageFeatureCardData = { ...defaultCard, ...props.card };
  render(<HomepageFeatureCard card={card} />);
}

describe("HomepageFeatureCard unit", () => {
  it("renders icon, title, body, foot label, and foot value", () => {
    renderCard();
    expect(screen.getByText("motion_photos_on")).toBeInTheDocument();
    expect(screen.getByText("Native .PSD Upload")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Open layered Photoshop documents directly — no conversion or flattening."
      )
    ).toBeInTheDocument();
    expect(screen.getByText("Direct .PSD Upload")).toBeInTheDocument();
    expect(screen.getByText("Photoshop Native")).toBeInTheDocument();
  });

  it("renders card as an article with pt-glass-card class", () => {
    renderCard();
    expect(screen.getByRole("article")).toHaveClass("pt-glass-card");
  });

  it("exposes card id on the article element", () => {
    renderCard();
    const article = screen.getByRole("article");
    expect(article).toHaveAttribute("id", "psd-native");
  });

  it("uses custom card data from props", () => {
    renderCard({
      card: {
        id: "layer-ordering",
        icon: "layers",
        title: "Smart Layer Ordering",
        body: "Reorder layers non-destructively before export.",
        footLabel: "Layer Control",
        footValue: "Non-destructive",
      },
    });
    expect(screen.getByText("Smart Layer Ordering")).toBeInTheDocument();
    expect(
      screen.getByText("Reorder layers non-destructively before export.")
    ).toBeInTheDocument();
    expect(screen.getByText("Layer Control")).toBeInTheDocument();
    expect(screen.getByText("Non-destructive")).toBeInTheDocument();
  });
});
