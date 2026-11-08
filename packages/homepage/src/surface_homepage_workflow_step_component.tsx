export interface HomepageWorkflowStepProps {
  number: string;
  title: string;
  body: string;
}

/**
 * Single numbered workflow step for the homepage landing surface.
 * Passive component surface (AES201 row 13): renders number, title, and body
 * from props; design tokens come exclusively from the `--pt-*`
 * CSS custom properties published in
 * `packages/shared/common/styles.css`.
 * The step root keeps the `pt-glass-card` class (test contract) while
 * `.pt-workflow-step` neutralises the card chrome so it reads as a plain
 * column inside the elevated workflow panel, matching the reference.
 */
export function HomepageWorkflowStep({
  number,
  title,
  body,
}: HomepageWorkflowStepProps) {
  return (
    <li className="pt-glass-card pt-workflow-step">
      <div className="pt-workflow-step-head">
        <span
          className="pt-workflow-step-number"
          data-testid="workflow-step-number"
        >
          {number}
        </span>
        <span className="pt-workflow-rule" aria-hidden="true" />
      </div>
      <h3 className="pt-workflow-step-title">{title}</h3>
      <p className="pt-workflow-step-body">{body}</p>
    </li>
  );
}
