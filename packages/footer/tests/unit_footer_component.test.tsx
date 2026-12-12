/**
 * Unit category (AES704): Footer renders from its props alone — passive
 * surface, no orchestrator, no business logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Footer } from "../src/surface_footer_component";
import type { FooterLink, FooterProps } from "../src/surface_footer_component";

const defaultLinks: FooterLink[] = [
  { label: "Docs", href: "#docs" },
  { label: "Status", href: "#status" },
  { label: "Community", href: "#community" },
];

function renderFooter(props: Partial<FooterProps> = {}) {
  const base: FooterProps = {
    statusLabel: "Systems Operational",
    quickLinks: defaultLinks,
    copyright: "© 2026 PSD Timelapse",
    ...props,
  };
  render(<Footer {...base} />);
}

describe("Footer unit", () => {
  it("renders site footer landmark", () => {
    renderFooter();
    expect(
      screen.getByRole("contentinfo", { name: "Site footer" }),
    ).toBeInTheDocument();
  });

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

  it("omits tagline", () => {
    renderFooter();
    expect(
      screen.queryByText("Apparel Layered PSD → Cinematic Video Generator"),
    ).toBeNull();
  });

  it("renders empty quick links when none provided", () => {
    renderFooter({ quickLinks: [] });
    expect(
      screen.queryByRole("link", { name: "Docs" }),
    ).not.toBeInTheDocument();
  });

  it("renders custom status label", () => {
    renderFooter({ statusLabel: "All Systems Go" });
    expect(screen.getByText("All Systems Go")).toBeInTheDocument();
  });

  it("renders custom copyright", () => {
    renderFooter({ copyright: "© 2025 Example Corp" });
    expect(screen.getByText("© 2025 Example Corp")).toBeInTheDocument();
  });

  it("renders empty state when no quick links and no status label", () => {
    renderFooter({ quickLinks: [], statusLabel: "", copyright: "" });
    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(
      screen.queryByRole("navigation", { name: "Quick links" }),
    ).not.toBeInTheDocument();
    // Issue 6: copyright must not render alongside the empty affordance.
    expect(screen.queryByText(/© 2026/)).not.toBeInTheDocument();
  });

  it("omits status block when statusLabel is empty string", () => {
    renderFooter({ statusLabel: "", quickLinks: defaultLinks });
    expect(screen.queryByLabelText("System status")).not.toBeInTheDocument();
  });

  it("omits quick links nav when quickLinks prop is undefined", () => {
    renderFooter({ quickLinks: undefined });
    expect(
      screen.queryByRole("navigation", { name: "Quick links" }),
    ).not.toBeInTheDocument();
    expect(screen.getByText("© 2026 PSD Timelapse")).toBeInTheDocument();
  });

  // Issue 6: copyright-only footer must render copyright normally, not the empty state.
  it("renders copyright-only footer without empty-state affordance", () => {
    renderFooter({ quickLinks: [], statusLabel: "" });
    expect(screen.getByText("© 2026 PSD Timelapse")).toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  // Issue 5: external-link new-tab cue coverage.
  it("external link gets target=_blank rel=noopener noreferrer and new-tab cue", () => {
    renderFooter({
      quickLinks: [{ label: "External", href: "https://example.com" }],
    });
    const link = screen.getByRole("link", { name: /External/ });
    expect(link).toHaveAttribute("target", "_blank");
    expect(link.getAttribute("rel")).toContain("noopener");
    expect(link.getAttribute("rel")).toContain("noreferrer");
    expect(screen.getByText("(opens in new tab)")).toBeInTheDocument();
    // Visible affordance for sighted users.
    expect(screen.getByText("↗")).toBeInTheDocument();
  });

  it("internal anchor does not get target=_blank", () => {
    renderFooter({
      quickLinks: [{ label: "Internal", href: "#section" }],
    });
    const link = screen.getByRole("link", { name: "Internal" });
    expect(link).not.toHaveAttribute("target", "_blank");
    expect(screen.queryByText("(opens in new tab)")).not.toBeInTheDocument();
  });
});
