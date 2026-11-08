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

/**
 * PR-5: showcase video card. Passive component surface — renders a single
 * showcase video poster with duration and layer badges, title, description,
 * author, and a nested preview link. The card itself is the `<a>` (query
 * contract: `div[class="pt-grid"] > a`), so "Lihat Preview" stays a span to
 * avoid a nested link. Layout comes from @shared/common helpers; design
 * tokens come exclusively from --pt-* CSS custom properties (AES406 passive).
 */
export function ShowcaseCard({ card }: { card: HomepageShowcaseCard }) {
  return (
    <a
      className="pt-glass-card pt-showcase-card"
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
        <span className="pt-duration-badge">
          <span className="material-symbols-outlined" aria-hidden="true">
            play_arrow
          </span>
          {card.duration}
        </span>
        <span className="pt-layer-badge">{card.layerBadge}</span>
        <span className="pt-play-badge" aria-hidden="true">
          <span className="material-symbols-outlined">play_arrow</span>
        </span>
      </div>
      <div className="pt-showcase-body">
        <h3 className="pt-showcase-title">{card.title}</h3>
        <p className="pt-showcase-desc">{card.description}</p>
        <div className="pt-card-author">
          <span className="pt-card-author-name">{card.author}</span>
          <span className="pt-card-preview">
            Lihat Preview
            <span className="material-symbols-outlined" aria-hidden="true">
              north_east
            </span>
          </span>
        </div>
      </div>
    </a>
  );
}
