/**
 * Smoke category (AES704): home boots and renders header + footer.
 * Renders HomeRoot with real section slots and asserts header and footer
 * are present. No artificial timers or 5s assertions.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomeRoot } from "../../root_web_main_entry";

describe("home boot smoke", () => {
  it("renders header and footer", () => {
    render(<HomeRoot />);

    expect(
      screen.getByRole("banner", { name: "Site header" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("contentinfo", { name: "Site footer" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Timelapse Studio")).toBeInTheDocument();
    expect(screen.getByText("© 2026 PSD Timelapse")).toBeInTheDocument();
  });
});
