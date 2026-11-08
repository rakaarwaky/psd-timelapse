/**
 * Single numbered workflow step for the homepage landing surface.
 * Passive component surface (AES201 row 13): renders number, title, and body
 * from props; design tokens come exclusively from the `--pt-*` CSS custom
 * properties published in `packages/shared/common/styles.css`.
 */
export interface HomepageWorkflowStepProps {
  number: string;
  title: string;
  body: string;
}

export function HomepageWorkflowStep({
  number,
  title,
  body,
}: HomepageWorkflowStepProps) {
  return (
    <li className="pt-glass-card" style={{ color: "var(--pt-on-surface)" }}>
      <span
        data-testid="workflow-step-number"
        style={{
          fontFamily: "var(--pt-font-mono)",
          color: "var(--pt-primary)",
        }}
      >
        {number}
      </span>
      <h3
        style={{
          fontSize: "var(--pt-text-headline-sm)",
          color: "var(--pt-on-surface)",
        }}
      >
        {title}
      </h3>
      <p
        style={{ fontSize: "var(--pt-text-body-md)", color: "var(--pt-muted)" }}
      >
        {body}
      </p>
    </li>
  );
}
