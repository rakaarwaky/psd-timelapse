/**
 * Integration category (AES704): HomepagePageLayout composes all section slots
 * in document order (Hero → Features → Showcase → Workflow → CTA → Footer)
 * inside <main>. Passive surface; no orchestrator, no business logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomepagePageLayout } from "../src/surface_homepage_page_layout";

function layoutSlot(name: string) {
  return <section data-testid={name}>{name}</section>;
}

function renderLayout() {
  render(
    <HomepagePageLayout
      header={layoutSlot("header")}
      hero={layoutSlot("hero")}
      features={layoutSlot("features")}
      showcase={layoutSlot("showcase")}
      workflow={layoutSlot("workflow")}
      cta={layoutSlot("cta")}
      footer={layoutSlot("footer")}
    />
  );
}

describe("HomepagePageLayout integration", () => {
  it("renders all sections in document order inside <main>", () => {
    renderLayout();
    const main = document.querySelector("main");
    expect(main).toBeInTheDocument();

    const sections = main.querySelectorAll("section[data-testid]");
    expect(sections).toHaveLength(7);

    const ids = Array.from(sections).map((el) => el.getAttribute("data-testid"));
    expect(ids).toEqual([
      "header",
      "hero",
      "features",
      "showcase",
      "workflow",
      "cta",
      "footer",
    ]);
  });

  it("renders every named slot passed to page_layout", () => {
    renderLayout();
    expect(screen.getByTestId("header")).toBeInTheDocument();
    expect(screen.getByTestId("hero")).toBeInTheDocument();
    expect(screen.getByTestId("features")).toBeInTheDocument();
    expect(screen.getByTestId("showcase")).toBeInTheDocument();
    expect(screen.getByTestId("workflow")).toBeInTheDocument();
    expect(screen.getByTestId("cta")).toBeInTheDocument();
    expect(screen.getByTestId("footer")).toBeInTheDocument();
  });

  it("has pt-shell pt-main classes on <main>", () => {
    renderLayout();
    const main = document.querySelector("main");
    expect(main).not.toBeNull();
    expect(main).toHaveClass("pt-shell");
    expect(main).toHaveClass("pt-main");
  });

  it("uses Hero → Features → Showcase → Workflow → CTA → Footer order", () => {
    renderLayout();
    const main = document.querySelector("main");
    const sections = Array.from(main.querySelectorAll("section[data-testid]"));
    const ids = sections.map((el) => el.getAttribute("data-testid"));
    expect(ids).toEqual([
      "header",
      "hero",
      "features",
      "showcase",
      "workflow",
      "cta",
      "footer",
    ]);
    const heroIdx = ids.indexOf("hero");
    const featuresIdx = ids.indexOf("features");
    const showcaseIdx = ids.indexOf("showcase");
    const workflowIdx = ids.indexOf("workflow");
    const ctaIdx = ids.indexOf("cta");
    const footerIdx = ids.indexOf("footer");
    expect(heroIdx).toBeLessThan(featuresIdx);
    expect(featuresIdx).toBeLessThan(showcaseIdx);
    expect(showcaseIdx).toBeLessThan(workflowIdx);
    expect(workflowIdx).toBeLessThan(ctaIdx);
    expect(ctaIdx).toBeLessThan(footerIdx);
  });
});
