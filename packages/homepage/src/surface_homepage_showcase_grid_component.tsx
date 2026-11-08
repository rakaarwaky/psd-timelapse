import {
  ShowcaseCard,
  type HomepageShowcaseCard,
} from "./surface_homepage_showcase_card_component";

/**
 * PR-5: showcase video grid. Passive component surface composing 3 video-card
 * showcases; layout helpers and --pt-* tokens come from @shared/common, so
 * this file carries no domain data and no business logic (AES406 passive).
 */
export interface HomepageShowcaseProps {
  eyebrow: string;
  heading: string;
  cards: HomepageShowcaseCard[];
}

export function ShowcaseGrid({ eyebrow, heading, cards }: HomepageShowcaseProps) {
  return (
    <section className="pt-main" aria-label="Showcase">
      <p className="pt-eyebrow">{eyebrow}</p>
      <h2>{heading}</h2>
      <div className="pt-grid">
        {cards.map((card) => (
          <ShowcaseCard key={card.id} card={card} />
        ))}
      </div>
    </section>
  );
}
