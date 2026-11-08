/**
 * Unit category (AES704): HomepageFooter renders from its props alone — passive
 * surface, no orchestrator, no business logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomepageFooter } from "../src/surface_homepage_footer_component";
import type {
  HomepageFooterLink,
  HomepageFooterProps,
} from "../src/surface_homepage_footer_component";

const defaultLinks: HomepageFooterLink[] = [
  { label: "Docs", href: "#docs" },
  { label: "Status", href: "#status" },
  { label: "Community", href: "#community" },
];

function renderFooter(props: Partial<HomepageFooterProps> = {}) {
  const base: HomepageFooterProps = {
    statusLabel: "Systems Operational",
    quickLinks: defaultLinks,
    copyright: "© 2026 PSD Timelapse",
    ...props,
  };
  render(<HomepageFooter {...base} />);
}

describe("HomepageFooter unit", () => {
  it("renders status label with status dot", () => {
    renderFooter();
    expect(screen.getByText("Systems Operational")).toBeInTheDocument();
  });

  it("renders all quick links", () => {
    renderFooter();
    expect(screen.getByRole("link", { name: "Docs" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Status" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Community" })).toBeInTheDocument();
  });

  it("renders copyright text", () => {
    renderFooter();
    expect(screen.getByText("© 2026 PSD Timelapse")).toBeInTheDocument();
  });

  it("renders empty quick links when none provided", () => {
    renderFooter({ quickLinks: [] });
    expect(screen.queryByRole("link", { name: "Docs" })).not.toBeInTheDocument();
  });

  it("renders custom status label", () => {
    renderFooter({ statusLabel: "All Systems Go" });
    expect(screen.getByText("All Systems Go")).toBeInTheDocument();
  });

  it("renders custom copyright", () => {
    renderFooter({ copyright: "© 2025 Example Corp" });
    expect(screen.getByText("© 2025 Example Corp")).toBeInTheDocument();
  });
});
