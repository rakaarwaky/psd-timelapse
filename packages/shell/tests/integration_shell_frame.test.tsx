/**
 * Integration category (AES704): ShellLayout composes header + hero +
 * content + footer in document order, matching the route-branch structure
 * in root_web_main_entry.ts. Verifies the shell frame wraps a page surface.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ShellLayout } from "../src/surface_shell_layout";
import { HeaderMenu, HeaderMenuHero } from "../../header/src/index";
import { Footer } from "../../footer/src/index";

const NAV_LINKS = [
  { id: "home", label: "Home", href: "#" },
  { id: "studio", label: "Studio", href: "#studio" },
  { id: "queue", label: "Queue", href: "#queue" },
  { id: "gallery", label: "Gallery", href: "#gallery" },
];

const USER = { name: "Devin Atelier", plan: "Pro License", initials: "DA" };

describe("ShellLayout integration — app page frame", () => {
  it("renders header, hero, content, footer in document order", () => {
    const { container } = render(
      <ShellLayout
        header={
          <HeaderMenu
            brandName="Timelapse Studio"
            brandIcon="motion_photos_on"
            queueCount={0}
            navLinks={NAV_LINKS}
            isMobileMenuOpen={false}
            onSettings={() => {}}
            user={USER}
          />
        }
        hero={
          <HeaderMenuHero
            tag="Queue"
            headline="Render Queue"
            headlineAccent="Track your active renders."
            subhead="Monitor render progress."
            metrics={[{ value: "1", label: "Active" }]}
          />
        }
        footer={
          <Footer
            statusLabel="System Status"
            quickLinks={[{ label: "Docs", href: "#docs" }]}
            copyright="© 2026 PSD Timelapse"
          />
        }
      >
        <main aria-label="Page content">Page body</main>
      </ShellLayout>,
    );

    const shell = container.firstElementChild as HTMLElement;
    expect(shell.className).toContain("pt-shell");
    expect(shell.className).toContain("pt-app-page");

    // Document order: header < hero < main content < footer
    const header = screen.getByRole("banner", { name: "Site header" });
    const hero = screen.getByRole("region", { name: "Hero" });
    const main = screen.getByRole("main", { name: "Page content" });
    const footer = screen.getByRole("contentinfo", { name: "Site footer" });

    // All four are direct children of the shell wrapper, so DOM child order
    // is the document order. compareDocumentPosition is reliable here.
    const shellEl = container.firstElementChild as HTMLElement;
    const children = Array.from(shellEl.children);
    const indexOf = (el: HTMLElement) => children.indexOf(el);
    expect(indexOf(header as HTMLElement)).toBeLessThan(indexOf(hero as HTMLElement));
    expect(indexOf(hero as HTMLElement)).toBeLessThan(indexOf(main as HTMLElement));
    expect(indexOf(main as HTMLElement)).toBeLessThan(indexOf(footer as HTMLElement));

    // Header nav renders inside shell
    expect(screen.getByRole("navigation", { name: "Main navigation" })).toBeInTheDocument();
    // Footer quick links render inside shell
    expect(screen.getByRole("link", { name: "Docs" })).toBeInTheDocument();
  });

  it("renders without hero (studio page shape)", () => {
    render(
      <ShellLayout
        header={
          <HeaderMenu
            brandName="Timelapse Studio"
            brandIcon="motion_photos_on"
            queueCount={0}
            navLinks={NAV_LINKS}
            isMobileMenuOpen={false}
            onSettings={() => {}}
            user={USER}
          />
        }
        footer={
          <Footer
            statusLabel="System Status"
            quickLinks={[{ label: "Docs", href: "#docs" }]}
            copyright="© 2026 PSD Timelapse"
          />
        }
      >
        <main aria-label="Studio content">Studio</main>
      </ShellLayout>,
    );
    expect(screen.queryByRole("region", { name: "Hero" })).not.toBeInTheDocument();
    expect(screen.getByRole("main", { name: "Studio content" })).toBeInTheDocument();
    expect(screen.getByRole("banner", { name: "Site header" })).toBeInTheDocument();
    expect(screen.getByRole("contentinfo", { name: "Site footer" })).toBeInTheDocument();
  });
});
