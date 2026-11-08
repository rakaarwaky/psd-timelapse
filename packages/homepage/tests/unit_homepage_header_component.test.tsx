/**
 * Unit category (AES704): HomepageHeader renders from its props alone — passive
 * surface, no orchestrator, no business logic.
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { HomepageHeader } from "../src/surface_homepage_header_component";
import type {
  HomepageHeaderProps,
  HomepageNavLink,
  HomepageUserProfile,
} from "../src/surface_homepage_header_component";

const defaultLinks: HomepageNavLink[] = [
  { id: "studio", label: "Studio", href: "#studio" },
  { id: "queue", label: "Queue", href: "#queue" },
  { id: "gallery", label: "Gallery", href: "#gallery" },
];

const defaultUser: HomepageUserProfile = {
  name: "Devin Atelier",
  plan: "Pro License",
  initials: "DA",
};

function renderHeader(props: Partial<HomepageHeaderProps> = {}) {
  const onOpenStudio = vi.fn();
  const onSettings = vi.fn();
  const base: HomepageHeaderProps = {
    brandName: "PSD Timelapse",
    brandIcon: "motion_photos_on",
    queueCount: 2,
    navLinks: defaultLinks,
    user: defaultUser,
    isMobileMenuOpen: false,
    onOpenStudio,
    onSettings,
    ...props,
  };
  render(<HomepageHeader {...base} />);
  return { onOpenStudio, onSettings };
}

describe("HomepageHeader unit", () => {
  it("renders brand name and brand icon", () => {
    renderHeader();
    expect(screen.getByText("PSD Timelapse")).toBeInTheDocument();
    expect(screen.getByText("motion_photos_on")).toBeInTheDocument();
  });

  it("renders all nav links", () => {
    renderHeader();
    expect(screen.getByText("Studio")).toBeInTheDocument();
    expect(screen.getByText("Queue")).toBeInTheDocument();
    expect(screen.getByText("Gallery")).toBeInTheDocument();
  });

  it("renders queue badge when queueCount > 0", () => {
    renderHeader();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByLabelText("2 items in queue")).toBeInTheDocument();
  });

  it("does not render queue badge when queueCount is 0", () => {
    renderHeader({ queueCount: 0 });
    expect(screen.queryByLabelText("items in queue")).not.toBeInTheDocument();
  });

  it("renders user profile when user is provided", () => {
    renderHeader();
    expect(screen.getByText("Devin Atelier")).toBeInTheDocument();
    expect(screen.getByText("Pro License")).toBeInTheDocument();
    expect(screen.getByText("DA")).toBeInTheDocument();
  });

  it("does not render user profile when user is undefined", () => {
    renderHeader({ user: undefined });
    expect(screen.queryByText("Devin Atelier")).not.toBeInTheDocument();
    expect(screen.queryByText("Pro License")).not.toBeInTheDocument();
  });

  it("calls onOpenStudio when Open Studio button is clicked", () => {
    const { onOpenStudio } = renderHeader();
    fireEvent.click(screen.getByRole("button", { name: "Open Studio" }));
    expect(onOpenStudio).toHaveBeenCalledTimes(1);
  });

  it("calls onSettings when Settings button is clicked", () => {
    const { onSettings } = renderHeader();
    fireEvent.click(screen.getByRole("button", { name: "Settings" }));
    expect(onSettings).toHaveBeenCalledTimes(1);
  });

  it("reflects mobile menu state on the header data attribute", () => {
    renderHeader();
    expect(screen.getByRole("banner")).toHaveAttribute(
      "data-mobile-menu",
      "closed",
    );
  });

  it("marks active nav link with aria-current", () => {
    const activeLinks: HomepageNavLink[] = [
      { id: "studio", label: "Studio", href: "#studio", active: true },
      { id: "queue", label: "Queue", href: "#queue" },
    ];
    renderHeader({ navLinks: activeLinks });
    const studioLink = screen.getByRole("link", { name: "Studio" });
    expect(studioLink).toHaveAttribute("aria-current", "page");
    const queueLink = screen.getByRole("link", { name: "Queue" });
    expect(queueLink).not.toHaveAttribute("aria-current");
  });
});
