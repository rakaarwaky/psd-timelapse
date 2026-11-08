/**
 * Passive view surface (role: view) — Hero section.
 *
 * Renders tag badge, headline with accent segment, subhead, dual CTA, and
 * metrics pill bar. Consumes --pt-* tokens only via inline style strings
 * resolved from the @shared/common stylesheet; holds no business logic
 * (AES406). AES201 row 13 compliant. AES304: no bypass comments.
 */

export interface HomepageCta {
  label: string;
  icon: string;
  href: string;
  variant: "white" | "subtle";
}

export interface HomepageMetric {
  value: string;
  label: string;
}

export interface HomepageHeroProps {
  tag: string;
  headline: string;
  headlineAccent: string;
  subhead: string;
  primaryCta: HomepageCta;
  secondaryCta: HomepageCta;
  metrics: HomepageMetric[];
  canvasLabel: string;
  canvasFps: string;
  canvasStatus: "live" | "idle";
}

export function HomepageHero({
  tag,
  headline,
  headlineAccent,
  subhead,
  primaryCta,
  secondaryCta,
  metrics,
  canvasLabel,
  canvasFps,
  canvasStatus,
}: HomepageHeroProps) {
  return (
    <section className="pt-glass" aria-label="Hero" data-testid="hero">
      <div className="pt-glass-card" data-testid="hero-card">
        <span
          data-testid="hero-tag"
          style={{
            backgroundColor: "var(--pt-surface-bright)",
            color: "var(--pt-on-primary)",
            borderRadius: "var(--pt-radius-full)",
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
            padding: "0.2rem 0.5rem",
          }}
        >
          {tag}
        </span>
        <h1
          data-testid="hero-headline"
          style={{
            fontFamily: "var(--pt-font-sans)",
            fontSize: "2.5rem",
            lineHeight: 1.1,
            color: "var(--pt-on-surface)",
          }}
        >
          {headline}{" "}
          <span style={{ color: "var(--pt-primary)" }}>{headlineAccent}</span>
        </h1>
        <p
          data-testid="hero-subhead"
          style={{
            color: "var(--pt-on-surface-variant)",
            fontFamily: "var(--pt-font-sans)",
            fontSize: "1rem",
            lineHeight: 1.6,
          }}
        >
          {subhead}
        </p>
        <div
          data-testid="hero-ctas"
          style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}
        >
          <a
            href={primaryCta.href}
            role="button"
            data-testid="hero-primary-cta"
            style={ctaStyle(primaryCta.variant)}
          >
            <span className="material-symbols-outlined">{primaryCta.icon}</span>{" "}
            {primaryCta.label}
          </a>
          <a
            href={secondaryCta.href}
            role="button"
            data-testid="hero-secondary-cta"
            style={ctaStyle(secondaryCta.variant)}
          >
            <span className="material-symbols-outlined">
              {secondaryCta.icon}
            </span>{" "}
            {secondaryCta.label}
          </a>
        </div>
        <div
          data-testid="hero-metrics"
          style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}
        >
          {metrics.map((m, i) => (
            <div
              key={String(i)}
              data-testid="hero-metric"
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "0.25rem",
              }}
            >
              <span
                data-testid="hero-metric-value"
                style={{
                  fontFamily: "var(--pt-font-mono)",
                  fontSize: "0.75rem",
                }}
              >
                {m.value}
              </span>
              <span
                data-testid="hero-metric-label"
                style={{
                  color: "var(--pt-muted)",
                  fontFamily: "var(--pt-font-sans)",
                  fontSize: "0.75rem",
                }}
              >
                {m.label}
              </span>
            </div>
          ))}
        </div>
        <div
          data-testid="hero-canvas"
          style={{
            display: "flex",
            gap: "0.5rem",
            alignItems: "center",
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
            color: "var(--pt-on-surface-dim)",
          }}
        >
          <span data-testid="hero-canvas-label">{canvasLabel}</span>
          <span data-testid="hero-canvas-fps">{canvasFps}</span>
          <span
            data-testid="hero-canvas-status"
            style={{
              color:
                canvasStatus === "live"
                  ? "var(--pt-primary)"
                  : "var(--pt-muted)",
            }}
          >
            {canvasStatus}
          </span>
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
