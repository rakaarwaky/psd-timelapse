/**
 * Passive component surface (role: component) — final CTA section.
 *
 * Renders eyebrow, heading, body, primary CTA, and secondary CTA. Consumes
 * --pt-* tokens only via inline style strings resolved from the @shared/common
 * stylesheet; holds no business logic (AES406). AES201 row 13 compliant.
 * AES304: no bypass comments.
 */

export interface HomepageCta {
  label: string;
  icon: string;
  href: string;
  variant: "white" | "subtle";
}

export interface HomepageCtaSectionProps {
  eyebrow: string;
  heading: string;
  body: string;
  primaryCta: HomepageCta;
  secondaryCta: HomepageCta;
}

export function HomepageCtaSection({
  eyebrow,
  heading,
  body,
  primaryCta,
  secondaryCta,
}: HomepageCtaSectionProps) {
  return (
    <section
      className="pt-glass"
      aria-label="CTA section"
      data-testid="cta-section"
    >
      <div className="pt-glass-card" data-testid="cta-section-card">
        <span
          data-testid="cta-eyebrow"
          style={{
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
            color: "var(--pt-primary)",
            textTransform: "uppercase",
            letterSpacing: "0.08em",
          }}
        >
          {eyebrow}
        </span>
        <h2
          data-testid="cta-heading"
          style={{
            fontFamily: "var(--pt-font-sans)",
            fontSize: "1.875rem",
            lineHeight: 1.2,
            color: "var(--pt-on-surface)",
          }}
        >
          {heading}
        </h2>
        <p
          data-testid="cta-body"
          style={{
            color: "var(--pt-on-surface-variant)",
            fontFamily: "var(--pt-font-sans)",
            fontSize: "1rem",
            lineHeight: 1.6,
          }}
        >
          {body}
        </p>
        <div
          data-testid="cta-buttons"
          style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}
        >
          <a
            href={primaryCta.href}
            role="button"
            data-testid="cta-primary"
            style={ctaStyle(primaryCta.variant)}
          >
            <span className="material-symbols-outlined">{primaryCta.icon}</span>{" "}
            {primaryCta.label}
          </a>
          <a
            href={secondaryCta.href}
            role="button"
            data-testid="cta-secondary"
            style={ctaStyle(secondaryCta.variant)}
          >
            <span className="material-symbols-outlined">
              {secondaryCta.icon}
            </span>{" "}
            {secondaryCta.label}
          </a>
        </div>
      </div>
    </section>
  );
}

function ctaStyle(variant: "white" | "subtle") {
  const base = {
    minWidth: "var(--pt-touch-target)",
    minHeight: "var(--pt-touch-target)",
    display: "inline-flex",
    alignItems: "center",
    gap: "0.25rem",
    textDecoration: "none",
    borderRadius: "var(--pt-radius)",
  };
  return variant === "white"
    ? {
        ...base,
        background: "var(--pt-on-background)",
        color: "var(--pt-background)",
        border: "1px solid var(--pt-outline)",
      }
    : {
        ...base,
        background: "transparent",
        color: "var(--pt-on-surface)",
        border: "1px solid var(--pt-outline-variant)",
      };
}
