import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the three numbered
 * workflow steps: Upload PSD → Order Layers → Render & Export, connected by
 * rule lines. Styled from shared `--pt-*` tokens / `.pt-*` classes; no
 * architectural imports (AES406).
 */
export interface WorkflowStepsProps {
  className?: string;
}

export function WorkflowSteps({ className }: WorkflowStepsProps): JSX.Element {
  const steps = [
    {
      id: "step-upload",
      number: "01",
      title: "Upload PSD",
      body: "Drag a layered Photoshop document. Timelapse reads the full layer tree, masks, and blend modes in place.",
    },
    {
      id: "step-order",
      number: "02",
      title: "Order Layers",
      body: "Reorder layers to define the cinematic sequence. Camera moves, easing, and exposure are inferred from the stack.",
    },
    {
      id: "step-render",
      number: "03",
      title: "Render & Export",
      body: "Render a 1080p 60 FPS H.264 MP4 in the cloud and download — or open it straight in Studio.",
    },
  ] as const;

  return (
    <section
      className={className ?? "pt-workflow-steps"}
      aria-label="Workflow steps"
      data-testid="workflow-steps"
    >
      <div className="pt-showcase-header">
        <h2 className="pt-section-title">How it works</h2>
        <p className="pt-section-subtitle">
          Three steps from layered PSD to cinematic MP4.
        </p>
      </div>

      <ol className="pt-workflow-list pt-grid" aria-label="Workflow">
        {steps.map((step, index) => (
          <li key={step.id} className="pt-workflow-card pt-glass-card">
            {index < steps.length - 1 && (
              <span
                className="pt-workflow-connector"
                aria-hidden="true"
              />
            )}
            <span className="pt-workflow-number" aria-hidden="true">
              {step.number}
            </span>
            <h3 className="pt-workflow-title">{step.title}</h3>
            <p className="pt-workflow-body">{step.body}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
