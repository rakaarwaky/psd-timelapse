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
    <section
      aria-label="Workflow"
      style={{
        display: "grid",
        gap: "var(--pt-space-xl)",
        padding: "var(--pt-space-xl)",
        color: "var(--pt-on-surface)",
      }}
    >
      <header>
        <p
          style={{
            color: "var(--pt-primary)",
            fontSize: "var(--pt-text-label-sm)",
          }}
        >
          {eyebrow}
        </p>
        <h2 style={{ fontSize: "var(--pt-text-headline-md)" }}>{heading}</h2>
        <p
          style={{
            color: "var(--pt-on-surface-dim)",
            fontSize: "var(--pt-text-body-md)",
          }}
        >
          {description}
        </p>
      </header>
      <ol
        className="pt-grid"
        style={{
          listStyle: "none",
          margin: 0,
          padding: 0,
        }}
      >
        {steps.map((step) => (
          <HomepageWorkflowStep key={step.number} {...step} />
        ))}
      </ol>
    </section>
  );
}
