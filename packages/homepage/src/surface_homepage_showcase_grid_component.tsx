import {
  ShowcaseCard,
  type HomepageShowcaseCard,
} from "./surface_homepage_showcase_card_component";

/**
 * PR-5: showcase video grid. Passive component surface composing 3 video-card
 * showcases inside a section head + 7xl measure. The inner grid div keeps the
 * exact `pt-grid` class (query contract: `div[class="pt-grid"] > a`), and
 * `.pt-showcase .pt-grid` widens it to 3 columns from 768px. Layout helpers
 * and --pt-* tokens come from @shared/common, so this file carries no domain
 * data and no business logic (AES406 passive).
 */
export interface HomepageShowcaseProps {
  eyebrow: string;
  heading: string;
  cards: HomepageShowcaseCard[];
}

export function ShowcaseGrid({
  eyebrow,
  heading,
  cards,
}: HomepageShowcaseProps) {
  return (
    <section className="pt-container pt-showcase" aria-label="Showcase">
      <div className="pt-section-head">
        <div className="pt-section-head-title">
          <span className="pt-eyebrow">{eyebrow}</span>
          <h2>{heading}</h2>
        </div>
      </div>
      <div className="pt-grid">
        {cards.map((card) => (
          <ShowcaseCard key={card.id} card={card} />
        ))}
      </div>
    </section>
  );
}
