/**
 * Integration category (AES704): ShowcaseGrid composes 3 video cards and
 * each card's preview link targets the showcase anchor (#showcase). Covers
 * showcase card composition (image, duration badge, layer badge, author,
 * preview link) — not router route resolution (see unit_homepage_router.test.ts).
 */

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  ShowcaseGrid,
} from "../src/surface_homepage_showcase_grid_component";
import {
  type HomepageShowcaseCard,
} from "../src/surface_homepage_showcase_card_component";

function card(overrides: Partial<HomepageShowcaseCard> & { id: string }): HomepageShowcaseCard {
  return {
    imageSrc: `https://example.com/${overrides.id}.jpg`,
    imageAlt: `${overrides.id} timelapse render`,
    duration: "00:12",
    layerBadge: "LAYERS // 8",
    title: `Showcase ${overrides.id}`,
    description: "A curated render.",
    author: "devin.atelier",
    previewHref: "#showcase",
    ...overrides,
  };
}

const CARDS: HomepageShowcaseCard[] = [
  card({ id: "hoodie" }),
  card({ id: "pants", duration: "00:22", layerBadge: "PANTS // 12 LAYERS" }),
  card({ id: "shirt" }),
];

describe("homepage ShowcaseGrid card composition", () => {
  it("composes three video cards under the showcase section", () => {
    render(
      <ShowcaseGrid
        eyebrow="Curated Renders"
        heading="Showcase Karya Desainer"
        cards={CARDS}
      />,
    );
    const section = screen.getByRole("region", { name: "Showcase" });
    expect(within(section).getAllByRole("link")).toHaveLength(3);
    expect(section).toHaveTextContent("Curated Renders");
    expect(section).toHaveTextContent("Showcase Karya Desainer");
    CARDS.forEach((c) => {
      expect(within(section).getByText(c.title)).toBeInTheDocument();
    });
  });

  it("every preview link navigates to the #showcase studio anchor", () => {
    render(<ShowcaseGrid eyebrow="Curated" heading="Renders" cards={CARDS} />);
    const links = screen.getAllByRole("link");
    links.forEach((link) => {
      expect(link).toHaveAttribute("href", "#showcase");
    });
  });

  it("each card exposes its badges and author beside the preview link", () => {
    render(<ShowcaseGrid eyebrow="Curated" heading="Renders" cards={CARDS} />);
    CARDS.forEach((c) => {
      const link = screen.getByRole("link", { name: `Preview ${c.title}` });
      expect(within(link).getByText(c.duration)).toBeInTheDocument();
      expect(within(link).getByText(c.layerBadge)).toBeInTheDocument();
      expect(within(link).getByText(c.author)).toBeInTheDocument();
    });
  });
});
