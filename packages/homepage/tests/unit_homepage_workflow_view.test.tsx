/**
 * Unit category (AES704): HomepageWorkflow renders eyebrow, heading, description,
 * and all steps from props alone — passive view surface, no state, no logic.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomepageWorkflow } from "../src/surface_homepage_workflow_view";
import type { HomepageWorkflowStepProps } from "../src/surface_homepage_workflow_step_component";

const STEP_A: HomepageWorkflowStepProps = {
  number: "01",
  title: "Upload PSD",
  body: "Open layered Photoshop documents directly.",
};
const STEP_B: HomepageWorkflowStepProps = {
  number: "02",
  title: "Order Layers",
  body: "Reorder layers non-destructively before export.",
};
const STEP_C: HomepageWorkflowStepProps = {
  number: "03",
  title: "Render & Export",
  body: "Encode H.264 timelapse to MP4.",
};

function renderWorkflow(props: Partial<{ steps: HomepageWorkflowStepProps[] }> = {}) {
  const base = {
    eyebrow: "Workflow",
    heading: "PSD to Video",
    description: "Render your layered Photoshop document into an MP4 timelapse.",
    steps: [STEP_A, STEP_B, STEP_C],
    ...props,
  };
  render(
    <HomepageWorkflow
      eyebrow={base.eyebrow}
      heading={base.heading}
      description={base.description}
      steps={base.steps}
    />,
  );
}

describe("HomepageWorkflow unit", () => {
  it("renders eyebrow, heading, description, and all steps", () => {
    renderWorkflow();
    expect(screen.getByText("Workflow")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "PSD to Video" })).toBeInTheDocument();
    expect(screen.getByText("Render your layered Photoshop document into an MP4 timelapse.")).toBeInTheDocument();
    expect(screen.getByText("01")).toBeInTheDocument();
    expect(screen.getByText("02")).toBeInTheDocument();
    expect(screen.getByText("03")).toBeInTheDocument();
    expect(screen.getByText("Upload PSD")).toBeInTheDocument();
    expect(screen.getByText("Order Layers")).toBeInTheDocument();
    expect(screen.getByText("Render & Export")).toBeInTheDocument();

    // Step bodies rendered
    expect(screen.getByText("Open layered Photoshop documents directly.")).toBeInTheDocument();
    expect(screen.getByText("Reorder layers non-destructively before export.")).toBeInTheDocument();
    expect(screen.getByText("Encode H.264 timelapse to MP4.")).toBeInTheDocument();
  });

  it("renders heading but zero step items when steps is empty", () => {
    renderWorkflow({ steps: [] });
    expect(screen.getByRole("heading", { name: "PSD to Video" })).toBeInTheDocument();
    expect(screen.queryAllByRole("listitem")).toHaveLength(0);
  });
});
