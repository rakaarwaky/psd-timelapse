import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the showcase reel:
 * a responsive grid of static video cards with poster placeholder, play
 * overlay, duration badge, layer-count chip, title, description, author,
 * and a "Lihat Preview" link. All content is hardcoded design copy; no video
 * or image assets are hotlinked. Styled from shared `--pt-*` tokens /
 * `.pt-*` classes; no architectural imports (AES406).
 */
export interface ShowcaseReelProps {
  className?: string;
}

export function ShowcaseReel({ className }: ShowcaseReelProps): JSX.Element {
  const cards = [
    {
      id: "reel-urban-hoodie",
      title: "Urban Utility Hoodie — Layer Decomposition",
      description:
        "14-layer product shot deconstructed into a 22-second cinematic loop.",
      author: "Devin Atelier",
      duration: "0:22",
      layerCount: 14,
    },
    {
      id: "reel-motion-grain",
      title: "Motion Grain Film — 60 FPS",
      description:
        "Grain overlay + parallax camera pass, rendered at 1080p cloud.",
      author: "Studio North",
      duration: "0:36",
      layerCount: 8,
    },
    {
      id: "reel-portrait-kinetic",
      title: "Portrait Kinetic Typo",
      description:
        "Layered type and portrait composited into a scroll-driven intro.",
      author: "Kai Marlowe",
      duration: "0:18",
      layerCount: 11,
    },
  ] as const;

  return (
    <section
      className={className ?? "pt-showcase-reel"}
      aria-label="Showcase reel"
      data-testid="showcase-reel"
    >
      <div className="pt-showcase-header">
        <h2 className="pt-section-title">Showcase</h2>
        <p className="pt-section-subtitle">
          Recent Timelapse Studio renders from the community.
        </p>
      </div>

      <div className="pt-showcase-grid pt-grid">
        {cards.map((card) => (
          <article
            key={card.id}
            className="pt-showcase-card pt-glass-card"
            aria-label={`Showcase: ${card.title}`}
          >
            <div
              className="pt-showcase-poster"
              role="img"
              aria-label="Poster placeholder"
            >
              <span className="pt-showcase-play-overlay" aria-hidden="true">
                <svg
                  width="22"
                  height="22"
                  viewBox="0 0 24 24"
                  fill="currentColor"
                >
                  <path d="M8 5.5v13l11-6.5-11-6.5Z" />
                </svg>
              </span>
              <span className="pt-showcase-duration">{card.duration}</span>
            </div>
            <div className="pt-showcase-body">
              <span className="pt-layer-count-chip">
                {card.layerCount} layers
              </span>
              <h3 className="pt-showcase-title">{card.title}</h3>
              <p className="pt-showcase-description">{card.description}</p>
              <div className="pt-showcase-footer">
                <span className="pt-showcase-author">{card.author}</span>
                <a
                  className="pt-preview-link"
                  href={`#${card.id}`}
                  aria-label={`Watch ${card.title}`}
                >
                  Lihat Preview
                </a>
              </div>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
