/**
 * Three-step workflow section (Upload PSD → Order Layers → Render & Export).
 * Passive view surface (AES201 row 13): composes the numbered workflow step
 * component and renders the section heading; design tokens come exclusively
 * from the `--pt-*` CSS custom properties published in
 * `packages/shared/common/styles.css`.
 */
import {
  HomepageWorkflowStep,
  type HomepageWorkflowStepProps,
} from "./surface_homepage_workflow_step_component";

export interface HomepageWorkflowProps {
  eyebrow: string;
  heading: string;
  description: string;
  steps: HomepageWorkflowStepProps[];
}

export function HomepageWorkflow({
  eyebrow,
  heading,
  description,
  steps,
}: HomepageWorkflowProps) {
  return (
    <section className="pt-container" aria-label="Workflow">
      <div className="pt-workflow-panel">
        <div className="pt-workflow-head">
          <span className="pt-eyebrow">{eyebrow}</span>
          <h2>{heading}</h2>
          <p className="pt-workflow-desc">{description}</p>
        </div>
        <ol className="pt-workflow-steps">
          {steps.map((step) => (
            <HomepageWorkflowStep key={step.number} {...step} />
          ))}
        </ol>
      </div>
    </section>
  );
}
