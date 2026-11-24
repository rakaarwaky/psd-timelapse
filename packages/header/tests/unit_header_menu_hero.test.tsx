import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HeaderMenuHero } from "../src/surface_header_menu_hero_view";
import type { HeaderMenuHeroProps } from "../src/surface_header_menu_hero_view";

const content: HeaderMenuHeroProps = {
  tag: "PSD TIMELAPSE",
  headline: "Bring your",
  headlineAccent: "layers to life",
  subhead: "Turn a layered document into a polished reveal video.",
};

describe("HeaderMenuHero passive surface", () => {
  it("renders the tag, headline, accent, and supporting copy", () => {
    render(<HeaderMenuHero {...content} />);

    expect(screen.getByRole("region", { name: "Hero" })).toBeInTheDocument();
    expect(screen.getByTestId("hero-tag")).toHaveTextContent("PSD TIMELAPSE");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Bring your layers to life");
    expect(screen.getByTestId("hero-subhead")).toHaveTextContent(
      "Turn a layered document into a polished reveal video.",
    );
  });

  it("omits optional calls to action and metrics when absent", () => {
    render(<HeaderMenuHero {...content} />);

    expect(screen.queryByTestId("hero-ctas")).not.toBeInTheDocument();
    expect(screen.queryByTestId("hero-metrics")).not.toBeInTheDocument();
  });

  it("renders the supplied primary and secondary calls to action", () => {
    render(
      <HeaderMenuHero
        {...content}
        primaryCta={{ label: "Open studio", icon: "movie", href: "#studio", variant: "white" }}
        secondaryCta={{ label: "See examples", icon: "play_arrow", href: "#gallery", variant: "subtle" }}
      />,
    );

    const ctas = screen.getByTestId("hero-ctas");
    expect(within(ctas).getByRole("button", { name: "Open studio" })).toHaveAttribute("href", "#studio");
    expect(within(ctas).getByRole("button", { name: "See examples" })).toHaveAttribute("href", "#gallery");
  });

  it("renders metrics in the provided order", () => {
    render(
      <HeaderMenuHero
        {...content}
        metrics={[
          { value: "3 min", label: "Average render" },
          { value: "4K", label: "Export quality" },
        ]}
      />,
    );

    const metrics = screen.getByTestId("hero-metrics");
    const items = within(metrics).getAllByTestId("hero-metric");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("3 min");
    expect(items[0]).toHaveTextContent("Average render");
    expect(items[1]).toHaveTextContent("4K");
    expect(items[1]).toHaveTextContent("Export quality");
  });
});
