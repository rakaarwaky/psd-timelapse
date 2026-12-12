/**
 * Unit category (AES704): ShellLayout renders from its props alone — passive
 * layout surface, no orchestrator, no business logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ShellLayout } from "../src/surface_shell_layout";

const header = <header aria-label="Site header">Header</header>;
const footer = <footer aria-label="Site footer">Footer</footer>;
const hero = <section aria-label="Hero">Hero</section>;
const content = <main aria-label="Page content">Content</main>;

describe("ShellLayout unit", () => {
  it("renders header, content, and footer slots", () => {
    render(
      <ShellLayout header={header} footer={footer}>
        {content}
      </ShellLayout>,
    );
    expect(
      screen.getByRole("banner", { name: "Site header" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("contentinfo", { name: "Site footer" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("main", { name: "Page content" }),
    ).toBeInTheDocument();
  });

  it("renders optional hero slot between header and content", () => {
    render(
      <ShellLayout header={header} hero={hero} footer={footer}>
        {content}
      </ShellLayout>,
    );
    expect(screen.getByRole("region", { name: "Hero" })).toBeInTheDocument();
    expect(
      screen.getByRole("main", { name: "Page content" }),
    ).toBeInTheDocument();
  });

  it("omits hero slot when not provided", () => {
    render(
      <ShellLayout header={header} footer={footer}>
        {content}
      </ShellLayout>,
    );
    expect(
      screen.queryByRole("region", { name: "Hero" }),
    ).not.toBeInTheDocument();
  });

  it("applies pt-shell and pt-app-page classes", () => {
    const { container } = render(
      <ShellLayout header={header} footer={footer}>
        {content}
      </ShellLayout>,
    );
    const shell = container.firstElementChild;
    expect(shell?.className).toContain("pt-shell");
    expect(shell?.className).toContain("pt-app-page");
  });

  it("appends custom className when provided", () => {
    const { container } = render(
      <ShellLayout header={header} footer={footer} className="custom-page">
        {content}
      </ShellLayout>,
    );
    const shell = container.firstElementChild;
    expect(shell?.className).toContain("custom-page");
  });
});
