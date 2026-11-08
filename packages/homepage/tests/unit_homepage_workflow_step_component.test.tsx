/**
 * Unit category (AES704): HomepageWorkflowStep renders number, title, and body
 * from props, with data-testid="workflow-step-number" and className="pt-glass-card".
 * Passive component surface — no state, no logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomepageWorkflowStep } from "../src/surface_homepage_workflow_step_component";

const PROPS = {
  number: "02",
  title: "Order Layers",
  body: "Reorder layers non-destructively before export.",
};

describe("HomepageWorkflowStep unit", () => {
  it("renders number, title, and body", () => {
    render(<HomepageWorkflowStep {...PROPS} />);
    expect(screen.getByText("02")).toBeInTheDocument();
    expect(screen.getByText("Order Layers")).toBeInTheDocument();
    expect(screen.getByText("Reorder layers non-destructively before export.")).toBeInTheDocument();
  });

  it("exposes data-testid=workflow-step-number", () => {
    render(<HomepageWorkflowStep {...PROPS} />);
    expect(screen.getByTestId("workflow-step-number")).toHaveTextContent("02");
  });

  it("has className pt-glass-card", () => {
    render(<HomepageWorkflowStep {...PROPS} />);
    expect(screen.getByTestId("workflow-step-number").closest("li")).toHaveClass("pt-glass-card");
  });
});
