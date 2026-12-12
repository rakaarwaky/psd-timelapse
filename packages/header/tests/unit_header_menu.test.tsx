// Performance: these are lightweight passive-surface tests; no timeout override needed.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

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

    expect(
      screen.getByRole("banner", { name: "Site header" }),
    ).toBeInTheDocument();
    expect(screen.getByText("PSD Timelapse")).toBeInTheDocument();
    expect(screen.getByText("motion_photos_on")).toBeInTheDocument();
    const navigation = screen.getByRole("navigation", {
      name: "Main navigation",
    });
    expect(
      within(navigation).getByRole("link", { name: /Studio/ }),
    ).toHaveAttribute("href", "#studio");
    expect(
      within(navigation).getByRole("link", { name: /Queue/ }),
    ).toHaveAttribute("href", "#queue");
    expect(
      within(navigation).getByRole("link", { name: /Gallery/ }),
    ).toHaveAttribute("href", "#gallery");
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

    const navigation = screen.getByRole("navigation", {
      name: "Main navigation",
    });
    expect(
      within(navigation).getByRole("link", { name: /Gallery/ }),
    ).toHaveAttribute("aria-current", "page");
    expect(
      within(navigation).getByRole("link", { name: "Help" }),
    ).toHaveAttribute("aria-current", "page");
    expect(
      within(navigation).getByRole("link", { name: /Studio/ }),
    ).not.toHaveAttribute("aria-current");
  });

  it("does not render a user profile chip even when `user` is supplied", () => {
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
    // Profile chip removed; only the glass login/logout action is rendered.
    expect(screen.queryByText("Ada Lovelace")).not.toBeInTheDocument();
    expect(
      screen.queryByText("Studio", { selector: ".pt-header-user-plan" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("AL")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /log in/i })).toBeInTheDocument();
  });

  it("exposes mobile menu state and the mobile navigation when open", () => {
    renderHeader({ isMobileMenuOpen: true });

    expect(screen.getByRole("banner", { name: "Site header" })).toHaveAttribute(
      "data-mobile-menu",
      "open",
    );
    const navigation = screen.getByRole("navigation", {
      name: "Mobile navigation",
    });
    expect(
      within(navigation).getByRole("link", { name: /Gallery/ }),
    ).toHaveAttribute("href", "#gallery");
    expect(screen.getAllByLabelText("2 items in queue")).toHaveLength(2);
  });

  it("toggles the mobile menu via the callback", () => {
    const onMenuToggle = vi.fn();
    renderHeader({ isMobileMenuOpen: false, onMenuToggle });

    const toggle = screen.getByRole("button", { name: /open menu/i });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(toggle);
    expect(onMenuToggle).toHaveBeenCalledOnce();
  });

  it("reflects the open state on the toggle and header when the menu is open", () => {
    renderHeader({ isMobileMenuOpen: true, onMenuToggle: vi.fn() });

    expect(screen.getByRole("button", { name: /close menu/i })).toHaveAttribute(
      "aria-expanded",
      "true",
    );
    expect(screen.getByRole("banner", { name: "Site header" })).toHaveAttribute(
      "data-mobile-menu",
      "open",
    );
  });

  it("renders without a toggle control when no callback is supplied", () => {
    renderHeader();
    expect(
      screen.queryByRole("button", { name: /menu/i }),
    ).not.toBeInTheDocument();
  });

  it("shows a glass 'Log in' when logged out and switches to 'Log out' when logged in (no profile chip)", () => {
    const { rerender } = renderHeader({ isLoggedIn: false });
    const loginBtn = screen.getByRole("button", { name: /log in/i });
    expect(loginBtn).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /log out/i }),
    ).not.toBeInTheDocument();
    // Glass styling applied; hardcoded profile chip removed.
    expect(loginBtn.className).toContain("pt-header-login");
    expect(loginBtn.className).toContain("pt-glass");
    expect(screen.queryByText("Devin Atelier")).not.toBeInTheDocument();
    expect(screen.queryByText("Pro License")).not.toBeInTheDocument();
    expect(screen.queryByText("DA")).not.toBeInTheDocument();

    // Logged in: glass "Log out" button, no "Log in", no profile chip.
    rerender(
      <HeaderMenu
        brandName="PSD Timelapse"
        brandIcon="motion_photos_on"
        queueCount={0}
        navLinks={links}
        isMobileMenuOpen={false}
        isLoggedIn={true}
      />,
    );
    const logoutBtn = screen.getByRole("button", { name: /log out/i });
    expect(logoutBtn).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /log in/i }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Devin Atelier")).not.toBeInTheDocument();
    expect(logoutBtn.className).toContain("pt-header-login");
    expect(logoutBtn.className).toContain("pt-glass");

    // Logout fires onLogout callback.
    const onLogout = vi.fn();
    rerender(
      <HeaderMenu
        brandName="PSD Timelapse"
        brandIcon="motion_photos_on"
        queueCount={0}
        navLinks={links}
        isMobileMenuOpen={false}
        isLoggedIn={true}
        onLogout={onLogout}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /log out/i }));
    expect(onLogout).toHaveBeenCalledOnce();
  });

  it("renders without error at representative prop states", () => {
    // The component is viewport-agnostic; the responsive grid lives in shared
    // styles.css (out of scope). This is a render-smoke test across open/closed states.
    for (const isMobileMenuOpen of [false, true]) {
      const { unmount } = renderHeader({ isMobileMenuOpen });
      expect(
        screen.getByRole("banner", { name: "Site header" }),
      ).toBeInTheDocument();
      expect(
        screen.getByRole("navigation", { name: "Main navigation" }),
      ).toBeInTheDocument();
      unmount();
    }
  });
});
