/**
 * PR-5: showcase card renders image, duration badge, layer badge, title,
 * author, and preview link. Passive component surface — no state, no logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  ShowcaseCard,
  type HomepageShowcaseCard,
} from "../src/surface_homepage_showcase_card_component";

const CARD: HomepageShowcaseCard = {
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

describe("HomepageShowcaseCard", () => {
  it("renders the image with lazy/async loading and alt text", () => {
    render(<ShowcaseCard card={CARD} />);
    const img = screen.getByRole("img", { name: CARD.imageAlt });
    expect(img).toHaveAttribute("src", CARD.imageSrc);
    expect(img).toHaveAttribute("loading", "lazy");
    expect(img).toHaveAttribute("decoding", "async");
  });

  it("renders the duration and layer badges", () => {
    render(<ShowcaseCard card={CARD} />);
    expect(screen.getByText(CARD.duration)).toBeInTheDocument();
    expect(screen.getByText(CARD.layerBadge)).toBeInTheDocument();
  });

  it("renders the title, description, and author", () => {
    render(<ShowcaseCard card={CARD} />);
    expect(screen.getByRole("heading", { name: CARD.title })).toBeInTheDocument();
    expect(screen.getByText(CARD.description)).toBeInTheDocument();
    expect(screen.getByText(CARD.author)).toBeInTheDocument();
  });

  it("exposes the preview link pointing at the showcase route", () => {
    render(<ShowcaseCard card={CARD} />);
    const link = screen.getByRole("link", { name: `Preview ${CARD.title}` });
    expect(link).toHaveAttribute("href", CARD.previewHref);
  });
});
