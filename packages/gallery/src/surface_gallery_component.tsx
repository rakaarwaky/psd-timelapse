import { useState } from "react";
import "../../shared/common/styles.css";

/** Surface-local view-model types (not persisted taxonomy VOs). */
export interface GalleryItem {
  readonly id: string;
  readonly title: string;
  /** Optional artwork for the media tile; absent → monogram tile. */
  readonly imageSrc?: string;
  readonly duration: string;
  readonly meta: string;
}

export interface GalleryFeatured extends GalleryItem {
  /** Source line beneath the title. */
  readonly path: string;
  /** Corner badges; the first one renders solid, the rest muted. */
  readonly badges: readonly string[];
  /** Media-tile tag shown beside the duration. */
  readonly mediaTag?: string;
  /** Relative stamp at the top right of the card. */
  readonly stamped?: string;
  /** Spec chips beneath the title; the last one renders muted. */
  readonly chips: readonly string[];
  /** Status line in the card footer. */
  readonly status?: string;
}

/**
 * Gallery surface props. Pure data in, callbacks out — surface-local
 * view-model types only, no Contract, Agent, or Capabilities imports
 * (AES201 row 13, AES406).
 */
export interface GallerySurfaceProps {
  /** Featured render card; absent → page head + recent grid only. */
  readonly featured: GalleryFeatured | null;
  /** Recent renders list. Consumer pre-caps; surface renders what it receives. */
  readonly recent: readonly GalleryItem[];
  /** Completed-render total shown in the page-head pill. */
  readonly completedCount: number;
  readonly onPlay: (id: string) => void;
  readonly onDownload: (id: string) => void;
  readonly onRefresh: () => void;
}

const NAV_LINKS: readonly {
  readonly label: string;
  readonly href: string;
  readonly badge?: string;
  readonly current?: boolean;
}[] = [
  { label: "Home", href: "#" },
  { label: "Studio", href: "#studio" },
  { label: "Queue", href: "#queue", badge: "2" },
  { label: "Gallery", href: "#gallery", current: true },
];

/** Fixed glass header: brand mark, capsule nav with the queue badge, user chip. */
function GalleryHeader() {
  return (
    <header className="pt-gallery-header">
      <a
        className="pt-gallery-brand"
        href="#"
        aria-label="Timelapse Studio home"
      >
        <span className="pt-gallery-brand-mark" aria-hidden="true">
          <span className="material-symbols-outlined">motion_photos_on</span>
        </span>
        <span className="pt-gallery-brand-name">TIMELAPSE STUDIO</span>
      </a>

      <nav className="pt-gallery-nav" aria-label="Primary">
        {NAV_LINKS.map((link) => (
          <a
            key={link.label}
            className="pt-gallery-nav-link"
            href={link.href}
            aria-current={link.current === true ? "page" : undefined}
          >
            <span>{link.label}</span>
            {link.badge !== undefined && (
              <span className="pt-gallery-nav-badge">{link.badge}</span>
            )}
          </a>
        ))}
      </nav>

      <div className="pt-gallery-user" aria-label="Signed in as Devin Atelier">
        <span className="pt-gallery-user-avatar" aria-hidden="true">
          DA
        </span>
        <span className="pt-gallery-user-text">
          <span className="pt-gallery-user-name">Devin Atelier</span>
          <span className="pt-gallery-user-plan">Pro Studio</span>
        </span>
      </div>
    </header>
  );
}

/** Page head: title, completed total, and the render search field. */
function GalleryPageHead({
  count,
  query,
  onQuery,
}: {
  count: number;
  query: string;
  onQuery: (value: string) => void;
}) {
  return (
    <div className="pt-gallery-head">
      <div className="pt-gallery-head-left">
        <h1 className="pt-gallery-title">GALLERY</h1>
        <span className="pt-gallery-count">{count} Completed</span>
      </div>
      <div className="pt-gallery-tools">
        <div className="pt-gallery-search">
          <span
            className="material-symbols-outlined pt-gallery-search-icon"
            aria-hidden="true"
          >
            search
          </span>
          <input
            className="pt-gallery-search-input"
            type="text"
            placeholder="Search renders..."
            aria-label="Search renders"
            value={query}
            onChange={(event) => onQuery(event.target.value)}
          />
        </div>
      </div>
    </div>
  );
}

/** Featured card: 16/10 media with play overlay plus the render detail column. */
function FeaturedCard({
  featured,
  onPlay,
  onDownload,
}: {
  featured: GalleryFeatured;
  onPlay: (id: string) => void;
  onDownload: (id: string) => void;
}) {
  return (
    <section className="pt-gallery-featured" aria-label="Featured render">
      <div className="pt-gallery-featured-media">
        {featured.imageSrc !== undefined ? (
          <img
            className="pt-gallery-featured-img"
            src={featured.imageSrc}
            alt={featured.title}
          />
        ) : (
          <span className="pt-gallery-featured-mono" aria-hidden="true">
            Ps
          </span>
        )}
        <button
          type="button"
          className="pt-gallery-featured-overlay"
          onClick={() => onPlay(featured.id)}
          aria-label={`Play ${featured.title}`}
        >
          <span className="pt-gallery-featured-play" aria-hidden="true">
            <span className="material-symbols-outlined">play_arrow</span>
          </span>
        </button>
        <div className="pt-gallery-featured-badges">
          <span className="pt-gallery-badge">{featured.duration}</span>
          {featured.mediaTag !== undefined && (
            <span className="pt-gallery-badge pt-gallery-badge-muted">
              {featured.mediaTag}
            </span>
          )}
        </div>
      </div>

      <div className="pt-gallery-featured-body">
        <div className="pt-gallery-featured-content">
          <div className="pt-gallery-featured-top">
            <div className="pt-gallery-featured-tags">
              {featured.badges.map((badge, index) => (
                <span
                  key={badge}
                  className={
                    index === 0
                      ? "pt-gallery-tag"
                      : "pt-gallery-tag pt-gallery-tag-muted"
                  }
                >
                  {badge}
                </span>
              ))}
            </div>
            {featured.stamped !== undefined && (
              <span className="pt-gallery-stamped">{featured.stamped}</span>
            )}
          </div>

          <div className="pt-gallery-featured-heading">
            <h2 className="pt-gallery-featured-title">{featured.title}</h2>
            <p className="pt-gallery-featured-path">{featured.path}</p>
          </div>

          <div className="pt-gallery-chips">
            {featured.chips.map((chip, index) => (
              <span
                key={chip}
                className={
                  index === featured.chips.length - 1
                    ? "pt-gallery-chip pt-gallery-chip-muted"
                    : "pt-gallery-chip"
                }
              >
                {chip}
              </span>
            ))}
          </div>
        </div>

        <div className="pt-gallery-featured-foot">
          <div className="pt-gallery-featured-actions">
            <button
              type="button"
              className="pt-gallery-play"
              onClick={() => onPlay(featured.id)}
            >
              <span className="material-symbols-outlined" aria-hidden="true">
                play_arrow
              </span>
              <span>Play Video</span>
            </button>
            <button
              type="button"
              className="pt-gallery-download"
              onClick={() => onDownload(featured.id)}
            >
              <span className="material-symbols-outlined" aria-hidden="true">
                download
              </span>
              <span>Download</span>
            </button>
          </div>
          {featured.status !== undefined && (
            <span className="pt-gallery-stamped">{featured.status}</span>
          )}
        </div>
      </div>
    </section>
  );
}

/** Recent card: media tile with duration badge plus title, meta, and actions. */
function RecentCard({
  item,
  onPlay,
  onDownload,
}: {
  item: GalleryItem;
  onPlay: (id: string) => void;
  onDownload: (id: string) => void;
}) {
  return (
    <article className="pt-gallery-card">
      <div className="pt-gallery-card-media">
        {item.imageSrc !== undefined ? (
          <img
            className="pt-gallery-card-img"
            src={item.imageSrc}
            alt={item.title}
          />
        ) : (
          <span className="pt-gallery-card-mono" aria-hidden="true">
            Ps
          </span>
        )}
        <span className="pt-gallery-card-duration">{item.duration}</span>
      </div>
      <div className="pt-gallery-card-row">
        <div className="pt-gallery-card-text">
          <span className="pt-gallery-card-title">{item.title}</span>
          <span className="pt-gallery-card-meta">{item.meta}</span>
        </div>
        <div className="pt-gallery-card-actions">
          <button
            type="button"
            className="pt-gallery-icon-btn"
            onClick={() => onPlay(item.id)}
            aria-label={`Play ${item.title}`}
          >
            <span className="material-symbols-outlined" aria-hidden="true">
              play_arrow
            </span>
          </button>
          <button
            type="button"
            className="pt-gallery-icon-btn"
            onClick={() => onDownload(item.id)}
            aria-label={`Download ${item.title}`}
          >
            <span className="material-symbols-outlined" aria-hidden="true">
              download
            </span>
          </button>
        </div>
      </div>
    </article>
  );
}

/** GalleryEmpty — empty state panel. */
function GalleryEmpty({ onRefresh }: { onRefresh: () => void }) {
  return (
    <section
      className="pt-gallery-panel"
      role="status"
      aria-label="No completed renders"
    >
      <p className="pt-gallery-panel-title">No completed renders yet</p>
      <p className="pt-gallery-panel-text">
        Render a PSD to see it appear here.
      </p>
      <button
        type="button"
        className="pt-gallery-panel-btn"
        onClick={onRefresh}
      >
        Refresh
      </button>
    </section>
  );
}

/**
 * GallerySurface — passive surface (role: component).
 * Surface-local view-model types only. No business logic, no domain calls.
 * States: empty / loaded — all prop-driven; search and view mode are
 * transient client state.
 */
export function GallerySurface(props: GallerySurfaceProps) {
  const { featured, recent, completedCount } = props;
  const { onPlay, onDownload, onRefresh } = props;
  const [query, setQuery] = useState("");
  const [view, setView] = useState<"grid" | "list">("grid");

  const needle = query.trim().toLowerCase();
  const matches = (title: string): boolean =>
    needle === "" || title.toLowerCase().includes(needle);
  const visibleRecent = recent.filter((item) => matches(item.title));
  const featuredVisible = featured !== null && matches(featured.title);
  const isEmpty = featured === null && recent.length === 0;

  return (
    <div className="pt-shell pt-gallery">
      <span className="pt-gallery-orb pt-gallery-orb-a" aria-hidden="true" />
      <span className="pt-gallery-orb pt-gallery-orb-b" aria-hidden="true" />
      <span className="pt-gallery-orb pt-gallery-orb-c" aria-hidden="true" />
      <span className="pt-gallery-radial" aria-hidden="true" />

      <GalleryHeader />

      <main className="pt-main pt-gallery-main">
        {isEmpty ? (
          <GalleryEmpty onRefresh={onRefresh} />
        ) : (
          <>
            <GalleryPageHead
              count={completedCount}
              query={query}
              onQuery={setQuery}
            />

            {featuredVisible && featured !== null && (
              <FeaturedCard
                featured={featured}
                onPlay={onPlay}
                onDownload={onDownload}
              />
            )}

            <section className="pt-gallery-recent" aria-label="Recent renders">
              <div className="pt-gallery-recent-head">
                <div className="pt-gallery-recent-label">
                  <h2 className="pt-gallery-recent-title">Recent Renders</h2>
                  <span className="pt-gallery-files">
                    {visibleRecent.length} Files
                  </span>
                </div>
                <div
                  className="pt-gallery-toggle"
                  role="group"
                  aria-label="View mode"
                >
                  <button
                    type="button"
                    className={
                      view === "grid"
                        ? "pt-gallery-toggle-btn pt-gallery-toggle-btn-on"
                        : "pt-gallery-toggle-btn"
                    }
                    aria-pressed={view === "grid"}
                    onClick={() => setView("grid")}
                  >
                    <span
                      className="material-symbols-outlined"
                      aria-hidden="true"
                    >
                      grid_view
                    </span>
                    <span>Grid</span>
                  </button>
                  <button
                    type="button"
                    className={
                      view === "list"
                        ? "pt-gallery-toggle-btn pt-gallery-toggle-btn-on"
                        : "pt-gallery-toggle-btn"
                    }
                    aria-pressed={view === "list"}
                    onClick={() => setView("list")}
                  >
                    <span
                      className="material-symbols-outlined"
                      aria-hidden="true"
                    >
                      view_list
                    </span>
                    <span>List</span>
                  </button>
                </div>
              </div>

              {visibleRecent.length > 0 ? (
                <div
                  className={
                    view === "grid"
                      ? "pt-gallery-grid"
                      : "pt-gallery-grid pt-gallery-grid-list"
                  }
                >
                  {visibleRecent.map((item) => (
                    <RecentCard
                      key={item.id}
                      item={item}
                      onPlay={onPlay}
                      onDownload={onDownload}
                    />
                  ))}
                </div>
              ) : (
                <p className="pt-gallery-none" role="status">
                  No renders match your search.
                </p>
              )}
            </section>
          </>
        )}
      </main>

      <footer className="pt-gallery-footer">
        <div className="pt-gallery-footer-inner">
          <div className="pt-gallery-footer-links">
            <span>© 2025 Timelapse Studio</span>
            <a href="#">Documentation</a>
            <a href="#">Privacy</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
