/**
 * PR-5: individual showcase video card. Passive component surface; all data
 * flows via props (AES201 row 13, AES406 passive). The preview link targets
 * the studio showcase route; images are lazy/async per the design doc §7.8.
 */
export interface HomepageShowcaseCard {
  id: string;
  imageSrc: string;
  imageAlt: string;
  duration: string;
  layerBadge: string;
  title: string;
  description: string;
  author: string;
  previewHref: string;
}

export function ShowcaseCard({ card }: { card: HomepageShowcaseCard }) {
  return (
    <a
      className="pt-glass-card"
      href={card.previewHref}
      aria-label={`Preview ${card.title}`}
    >
      <div className="pt-card-media">
        <img
          src={card.imageSrc}
          alt={card.imageAlt}
          loading="lazy"
          decoding="async"
        />
        <span className="pt-duration-badge">{card.duration}</span>
        <span className="pt-layer-badge">{card.layerBadge}</span>
      </div>
      <div className="pt-card-body">
        <h3>{card.title}</h3>
        <p>{card.description}</p>
        <span className="pt-card-author">{card.author}</span>
      </div>
    </a>
  );
}
