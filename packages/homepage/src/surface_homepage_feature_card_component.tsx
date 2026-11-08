export interface HomepageFeatureCard {
  id: string;
  icon: string;
  title: string;
  body: string;
  footLabel: string;
  footValue: string;
}

/**
 * Passive component surface (role: component): single feature card with icon,
 * title, body, and foot label/value pair. Holds no business logic; all data
 * flows through props. Consumes --pt-* tokens defined in packages/shared/common/styles.css
 * as inline CSS var() values, and .pt-glass-card class (AES201 row 13 compliant).
 */
export function HomepageFeatureCard({ card }: { card: HomepageFeatureCard }) {
  return (
    <article
      className="pt-glass-card"
      id={card.id}
      aria-label={card.title}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "var(--pt-space-sm)",
        padding: `var(--pt-space-md) var(--pt-space-lg)`,
        borderRadius: "var(--pt-radius-md)",
      }}
    >
      <span
        className="card-icon"
        aria-hidden="true"
        style={{
          fontSize: "var(--pt-text-headline-lg)",
          lineHeight: 1,
        }}
      >
        {card.icon}
      </span>
      <h3
        className="card-title"
        style={{
          fontFamily: "var(--pt-font-sans)",
          fontSize: "var(--pt-text-headline-md)",
          fontWeight: 600,
          color: "var(--pt-on-surface)",
          margin: 0,
          letterSpacing: "-0.02em",
        }}
      >
        {card.title}
      </h3>
      <p
        className="card-body"
        style={{
          fontFamily: "var(--pt-font-sans)",
          fontSize: "var(--pt-text-body-md)",
          color: "var(--pt-on-surface-variant)",
          lineHeight: 1.5,
          margin: 0,
        }}
      >
        {card.body}
      </p>
      <div
        className="card-foot"
        style={{
          display: "flex",
          alignItems: "baseline",
          gap: "var(--pt-space-xs)",
          marginTop: "auto",
        }}
      >
        <span
          className="card-foot-label"
          style={{
            fontFamily: "var(--pt-font-mono)",
            fontSize: "var(--pt-text-label-sm)",
            color: "var(--pt-muted)",
          }}
        >
          {card.footLabel}
        </span>
        <span
          className="card-foot-value"
          style={{
            fontFamily: "var(--pt-font-mono)",
            fontSize: "var(--pt-text-label-sm)",
            color: "var(--pt-on-surface)",
            fontWeight: 600,
          }}
        >
          {card.footValue}
        </span>
      </div>
    </article>
  );
}
