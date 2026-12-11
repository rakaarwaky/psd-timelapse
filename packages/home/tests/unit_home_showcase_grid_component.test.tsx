/**
 * Unit category (AES704): ShowcaseGrid renders eyebrow, heading, and all cards
 * from props alone — passive component surface, no state, no logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ShowcaseGrid } from "../src/surface_home_showcase_grid_component";
import type { HomeShowcaseCard } from "../src/surface_home_showcase_card_component";

const CARD_A: HomeShowcaseCard = {
  id: "hoodie",
  imageSrc: "https://example.com/hoodie-poster.jpg",
  imageAlt: "Urban utility hoodie timelapse render",
  duration: "00:22",
  layerBadge: "HOODIE // 12 LAYERS",
  title: "Urban Utility Hoodie",
  description: "Layer by layer breakdown of a garment build.",
  author: "devin.atelier",
  previewHref: "#showcase",
};

const CARD_B: HomeShowcaseCard = {
  id: "jacket",
  imageSrc: "https://example.com/jacket-poster.jpg",
  imageAlt: "Workwear jacket timelapse render",
  duration: "00:18",
  layerBadge: "JACKET // 14 LAYERS",
  title: "Workwear Jacket",
  description: "Pocket-by-pocket breakdown of a workwear build.",
  author: "studio.fine",
  previewHref: "#showcase",
};

function renderGrid(props: Partial<{ cards: HomeShowcaseCard[] }> = {}) {
  const base = {
    eyebrow: "Showcase",
    heading: "Featured Timelapses",
    cards: [CARD_A, CARD_B],
    ...props,
  };
  render(
    <ShowcaseGrid
      eyebrow={base.eyebrow}
      heading={base.heading}
      cards={base.cards}
    />,
  );
}

describe("ShowcaseGrid unit", () => {
  it("renders eyebrow, heading, and all cards", () => {
    renderGrid();
    expect(screen.getByText("Showcase")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Featured Timelapses" }),
    ).toBeInTheDocument();

    const cardA = screen.getByRole("link", { name: `Preview ${CARD_A.title}` });
    expect(cardA).toHaveAttribute("href", CARD_A.previewHref);
    expect(cardA).toHaveAttribute("aria-label", `Preview ${CARD_A.title}`);
    expect(cardA).toHaveTextContent(CARD_A.duration);
    expect(cardA).toHaveTextContent(CARD_A.layerBadge);
    expect(cardA).toHaveTextContent(CARD_A.title);
    expect(cardA).toHaveTextContent(CARD_A.description);
    expect(cardA).toHaveTextContent(CARD_A.author);

    const cardB = screen.getByRole("link", { name: `Preview ${CARD_B.title}` });
    expect(cardB).toHaveAttribute("href", CARD_B.previewHref);
    expect(cardB).toHaveAttribute("aria-label", `Preview ${CARD_B.title}`);
    expect(cardB).toHaveTextContent(CARD_B.duration);
    expect(cardB).toHaveTextContent(CARD_B.layerBadge);
    expect(cardB).toHaveTextContent(CARD_B.title);
    expect(cardB).toHaveTextContent(CARD_B.description);
    expect(cardB).toHaveTextContent(CARD_B.author);
  });

  it("renders each card with key={card.id}", () => {
    renderGrid();
    const section = screen.getByRole("region", { name: "Showcase" });
    const cards = section.querySelectorAll('div[class="pt-grid"] > a');
    expect(cards).toHaveLength(2);
  });

  it("renders heading and eyebrow but zero cards when cards is empty", () => {
    renderGrid({ cards: [] });
    expect(screen.getByText("Showcase")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Featured Timelapses" }),
    ).toBeInTheDocument();
    expect(screen.queryAllByRole("link")).toHaveLength(0);
  });
});
