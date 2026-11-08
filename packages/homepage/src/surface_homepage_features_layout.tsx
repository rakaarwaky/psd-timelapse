import { HomepageFeatureCard } from "./surface_homepage_feature_card_component";
import type {
  HomepageFeatureCard as HomepageFeatureCardData,
} from "./surface_homepage_feature_card_component";

export interface HomepageFeaturesProps {
  eyebrow: string;
  heading: string;
  description: string;
  cards: HomepageFeatureCardData[];
}

/**
 * Passive layout surface (role: layout): features grid container composing
 * feature cards. Uses .pt-grid breakpoint-driven column counts
 * (1 col / 2 col @1024px / 3 col @1440px) from packages/shared/common/styles.css
 * and --pt-space-md gap. Imports only --pt-* tokens via @shared/common alias
 * and the feature card component surface (AES201 row 13 compliant).
 */
export function HomepageFeatures({
  eyebrow,
  heading,
  description,
  cards,
}: HomepageFeaturesProps) {
  return (
    <section
      className="pt-grid"
      aria-labelledby="features-heading"
      style={{
        gap: "var(--pt-space-md)",
        marginBottom: "var(--pt-space-lg)",
      }}
    >
      <div className="features-eyebrow" aria-hidden="true">
        <span
          className="eyebrow-text"
          style={{
            fontFamily: "var(--pt-font-mono)",
            fontSize: "var(--pt-text-label-md)",
            color: "var(--pt-primary)",
            fontWeight: 600,
            letterSpacing: "0.05em",
            textTransform: "uppercase",
          }}
        >
          {eyebrow}
        </span>
      </div>
      <h2
        id="features-heading"
        className="features-heading"
        style={{
          fontFamily: "var(--pt-font-sans)",
          fontSize: "var(--pt-text-headline-xl)",
          fontWeight: 600,
          color: "var(--pt-on-surface)",
          margin: "0 0 var(--pt-space-sm) 0",
          letterSpacing: "-0.03em",
        }}
      >
        {heading}
      </h2>
      <p
        className="features-description"
        style={{
          fontFamily: "var(--pt-font-sans)",
          fontSize: "var(--pt-text-body-md)",
          color: "var(--pt-on-surface-variant)",
          lineHeight: 1.6,
          margin: "0 0 var(--pt-space-lg) 0",
        }}
      >
        {description}
      </p>
      {cards.map((card) => (
        <HomepageFeatureCard key={card.id} card={card} />
      ))}
    </section>
  );
}
