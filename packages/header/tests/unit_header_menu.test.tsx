import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HeaderMenu } from "../src/surface_header_menu_component";
import type {
  HeaderMenuProps,
  NavLink,
} from "../src/surface_header_menu_component";

const links: NavLink[] = [
  { id: "studio", label: "Studio", href: "#studio" },
  { id: "queue", label: "Queue", href: "#queue" },
  { id: "gallery", label: "Gallery", href: "#gallery" },
];

function headerElement(props: Partial<HeaderMenuProps> = {}) {
  const defaults: HeaderMenuProps = {
    brandName: "PSD Timelapse",
    brandIcon: "motion_photos_on",
    queueCount: 2,
    navLinks: links,
    isMobileMenuOpen: false,
  };
  return <HeaderMenu {...defaults} {...props} />;
}

function renderHeader(props: Partial<HeaderMenuProps> = {}) {
  return render(headerElement(props));
}

describe("HeaderMenu passive surface", () => {
  it("renders the brand and navigation from props", () => {
    renderHeader();

    expect(screen.getByRole("banner", { name: "Site header" })).toBeInTheDocument();
    expect(screen.getByText("PSD Timelapse")).toBeInTheDocument();
    expect(screen.getByText("motion_photos_on")).toBeInTheDocument();
    const navigation = screen.getByRole("navigation", { name: "Main navigation" });
    expect(within(navigation).getByRole("link", { name: /Studio/ })).toHaveAttribute("href", "#studio");
    expect(within(navigation).getByRole("link", { name: /Queue/ })).toHaveAttribute("href", "#queue");
    expect(within(navigation).getByRole("link", { name: /Gallery/ })).toHaveAttribute("href", "#gallery");
  });

  it("shows a plural queue badge and hides it when the queue is empty", () => {
    const { rerender } = renderHeader();
    expect(screen.getByLabelText("2 items in queue")).toHaveTextContent("2");

    rerender(headerElement({ queueCount: 0 }));
    expect(screen.queryByLabelText(/items? in queue/)).not.toBeInTheDocument();
  });

  it("uses a singular accessible queue label for one queued item", () => {
    renderHeader({ queueCount: 1 });
    expect(screen.getByLabelText("1 item in queue")).toHaveTextContent("1");
  });

  it("marks an active page and an explicitly active link", () => {
    renderHeader({
      activePage: "gallery",
      navLinks: [
        ...links,
        { id: "help", label: "Help", href: "#help", active: true },
      ],
    });

    const navigation = screen.getByRole("navigation", { name: "Main navigation" });
    expect(within(navigation).getByRole("link", { name: /Gallery/ })).toHaveAttribute("aria-current", "page");
    expect(within(navigation).getByRole("link", { name: "Help" })).toHaveAttribute("aria-current", "page");
    expect(within(navigation).getByRole("link", { name: /Studio/ })).not.toHaveAttribute("aria-current");
  });

  it("renders the user profile only when supplied", () => {
    const { rerender } = renderHeader();
    expect(screen.queryByText("Ada Lovelace")).not.toBeInTheDocument();

    rerender(
      <HeaderMenu
        brandName="PSD Timelapse"
        brandIcon="motion_photos_on"
        queueCount={0}
        navLinks={links}
        isMobileMenuOpen={false}
        user={{ name: "Ada Lovelace", plan: "Studio", initials: "AL" }}
      />,
    );
    expect(screen.getByText("Ada Lovelace")).toBeInTheDocument();
    expect(screen.getByText("Studio", { selector: ".pt-header-user-plan" })).toBeInTheDocument();
    expect(screen.getByText("AL")).toBeInTheDocument();
  });

  it("exposes mobile menu state and the mobile navigation when open", () => {
    renderHeader({ isMobileMenuOpen: true });

    expect(screen.getByRole("banner", { name: "Site header" })).toHaveAttribute("data-mobile-menu", "open");
    const navigation = screen.getByRole("navigation", { name: "Mobile navigation" });
    expect(within(navigation).getByRole("link", { name: /Gallery/ })).toHaveAttribute("href", "#gallery");
    expect(screen.getAllByLabelText("2 items in queue")).toHaveLength(2);
  });
});
