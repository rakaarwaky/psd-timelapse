export interface HomepageFeatureCard {
  id: string;
  icon: string;
  title: string;
  body: string;
  footLabel: string;
  footValue: string;
}

/**
 * Passive component surface (role: component): single feature card with icon
 * in a glass tile, title, body, and a hairline-separated foot label/value
 * row. Holds no business logic; all data flows through props. Keeps the
 * `pt-glass-card` class (test contract) and layers `.pt-feature-card` layout
 * on top (AES201 row 13 compliant).
 */
export function HomepageFeatureCard({ card }: { card: HomepageFeatureCard }) {
  return (
    <article
      className="pt-glass-card pt-feature-card"
      id={card.id}
      aria-label={card.title}
    >
      <span className="pt-card-icon" aria-hidden="true">
        <span className="material-symbols-outlined">{card.icon}</span>
      </span>
      <h3 className="pt-card-title">{card.title}</h3>
      <p className="pt-card-body">{card.body}</p>
      <div className="pt-card-foot">
        <span className="pt-card-foot-label">{card.footLabel}</span>
        <span className="pt-card-foot-value">{card.footValue}</span>
      </div>
    </article>
  );
}
