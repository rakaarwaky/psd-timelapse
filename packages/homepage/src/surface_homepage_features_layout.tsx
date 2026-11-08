import {
  HomepageFeatureCard,
  type HomepageFeatureCard as HomepageFeatureCardData,
} from "./surface_homepage_feature_card_component";

export interface HomepageFeaturesProps {
  eyebrow: string;
  heading: string;
  description: string;
  cards: HomepageFeatureCardData[];
}

/**
 * Passive layout surface (role: layout): features grid container composing
 * feature cards. The section itself carries `.pt-grid` (breakpoint-driven
 * column counts from packages/shared/common/styles.css) plus `.pt-container`
 * for the 7xl measure; the header row spans every column via
 * `.pt-section-head { grid-column: 1 / -1 }`. Tokens come exclusively from
 * `--pt-*`; imports the feature card component surface via relative path per
 * AES201 row 13.
 */
export function HomepageFeatures({
  eyebrow,
  heading,
  description,
  cards,
}: HomepageFeaturesProps) {
  return (
    <section
      className="pt-container pt-grid pt-section"
      aria-labelledby="features-heading"
    >
      <div className="pt-section-head">
        <div className="pt-section-head-title">
          <span className="pt-eyebrow">{eyebrow}</span>
          <h2 id="features-heading">{heading}</h2>
        </div>
        <p className="pt-section-head-aside">{description}</p>
      </div>
      {cards.map((card) => (
        <HomepageFeatureCard key={card.id} card={card} />
      ))}
    </section>
  );
}
