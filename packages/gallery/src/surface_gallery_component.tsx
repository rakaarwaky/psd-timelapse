import { useState, useEffect, useMemo, useRef } from "react";

/** Surface-local view-model types (not persisted taxonomy VOs). */
export interface GalleryItem {
  readonly id: string;
  readonly title: string;
  /** Optional artwork for the media tile; absent → monogram tile. */
  readonly imageSrc?: string;
  readonly duration: string;
  readonly meta: string;
  /** Object-URL or `/api` download URL for the rendered MP4. */
  readonly videoUrl?: string;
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
  readonly onDownload: (id: string) => Promise<void>;
  readonly onRefresh: () => void;
  /** Optional callback invoked when the video player modal is closed. */
  readonly onClose?: () => void;
  /** Optional callback invoked when a download fails. */
  readonly onDownloadError?: () => void;
  /** Optional download-error flag (set by container when downloadOutput rejects). */
  readonly downloadError?: boolean;
  /** Optional loading state */
  readonly loading?: boolean;
  /**
   * Optional load-error state. When set, the surface renders an error panel
   * with a retry affordance instead of the empty panel. `null`/absent means
   * no error.
   */
  readonly error?: { readonly code?: string; readonly message?: string } | null;
  /**
   * Optional run id to auto-open in the play modal once, on mount (used by
   * the Queue completed-card → Gallery navigation). Absent → no auto-open;
   * within Gallery, Play requires an explicit click.
   */
  readonly initialActiveModalId?: string | null;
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
          {query ? (
            <button
              type="button"
              onClick={() => onQuery("")}
              style={{
                background: "none",
                border: "none",
                color: "var(--pt-muted, #8b919d)",
                cursor: "pointer",
                minHeight: "var(--pt-touch-target, 44px)",
                minWidth: "var(--pt-touch-target, 44px)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                padding: 0,
              }}
              aria-label="Clear search"
            >
              ✕
            </button>
          ) : null}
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
        Render a PSD in Studio to see finished timelapses appear here.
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

/** GalleryError — load-error state panel with retry. */
function GalleryError({
  error,
  onRefresh,
}: {
  error: { readonly code?: string; readonly message?: string };
  onRefresh: () => void;
}) {
  return (
    <section
      className="pt-gallery-panel"
      style={{
        border: "1px solid var(--pt-error, #ff6b6b)",
        borderColor: "rgba(255, 107, 107, 0.4)",
      }}
      role="alert"
      aria-label="Gallery load error"
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.5rem",
          justifyContent: "center",
        }}
      >
        <span
          className="material-symbols-outlined"
          style={{ color: "var(--pt-error, #ff6b6b)", fontSize: "22px" }}
          aria-hidden="true"
        >
          error_outline
        </span>
        <p
          className="pt-gallery-panel-title"
          style={{ color: "var(--pt-error, #ff6b6b)" }}
        >
          Could not load renders
        </p>
      </div>
      {error.code ? (
        <code className="pt-gallery-panel-code">{error.code}</code>
      ) : null}
      <p className="pt-gallery-panel-text">
        {error.message ?? "Please try again."}
      </p>
      <button
        type="button"
        className="pt-gallery-panel-btn"
        onClick={onRefresh}
      >
        Retry
      </button>
    </section>
  );
}

/** Video preview modal overlay */
function VideoPlayerModal({
  title,
  imageSrc,
  videoUrl,
  onClose,
  onDownload,
}: {
  title: string;
  imageSrc?: string;
  videoUrl?: string;
  onClose: () => void;
  onDownload: () => void;
}) {
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const previouslyFocused = document.activeElement as HTMLElement | null;
    const node = dialogRef.current;
    const focusables = (): HTMLElement[] =>
      node
        ? Array.from(
            node.querySelectorAll<HTMLElement>(
              'button, [href], video, [tabindex]:not([tabindex="-1"])',
            ),
          )
        : [];
    // Initial focus adjacent to content: last focusable before close button
    // (download button), not the close button itself.
    const contentFocusable = focusables().slice(0, -1);
    contentFocusable[0]?.focus();
    // Mark main inert for assistive technology while modal is open.
    const mainEl = document.querySelector<HTMLElement>(".pt-main");
    if (mainEl) mainEl.inert = true;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
        return;
      }
      if (e.key === "Tab") {
        const f = focusables();
        if (f.length === 0) return;
        const first = f[0];
        const last = f[f.length - 1];
        // Guard: if focus is outside the dialog, redirect to first.
        if (node && !node.contains(document.activeElement)) {
          e.preventDefault();
          first.focus();
          return;
        }
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      const mainEl = document.querySelector<HTMLElement>(".pt-main");
      if (mainEl) mainEl.inert = false;
      previouslyFocused?.focus();
    };
  }, [onClose]);

  return (
    <div
      ref={dialogRef}
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 1000,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        backgroundColor: "rgba(0, 0, 0, 0.75)",
        backdropFilter: "blur(16px)",
        padding: "1.5rem",
      }}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={`Preview video: ${title}`}
    >
      <div
        className="pt-glass-card"
        style={{
          width: "100%",
          maxWidth: "760px",
          background: "rgba(16, 24, 38, 0.95)",
          border: "1px solid rgba(255, 255, 255, 0.15)",
          borderRadius: "var(--pt-radius-lg, 12px)",
          overflow: "hidden",
          boxShadow: "0 24px 64px rgba(0, 0, 0, 0.8)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "1rem 1.25rem",
            borderBottom: "1px solid rgba(255, 255, 255, 0.08)",
          }}
        >
          <div
            style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}
          >
            <span
              className="material-symbols-outlined"
              style={{ color: "var(--pt-primary, #6366f1)" }}
            >
              movie
            </span>
            <span
              style={{ fontWeight: 600, fontSize: "14px", color: "#ffffff" }}
            >
              {title}
            </span>
            <span className="pt-gallery-badge">1080p 60fps</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close video player"
            style={{
              background: "none",
              border: "none",
              color: "var(--pt-muted, #8b919d)",
              fontSize: "18px",
              cursor: "pointer",
              padding: "4px 8px",
              lineHeight: 1,
            }}
          >
            ✕
          </button>
        </div>

        <div
          style={{
            position: "relative",
            aspectRatio: "16 / 10",
            backgroundColor: "#070a0e",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          {videoUrl ? (
            <video
              src={videoUrl}
              controls
              autoPlay
              style={{
                width: "100%",
                height: "100%",
                objectFit: "contain",
              }}
            />
          ) : (
            <>
              {imageSrc ? (
                <img
                  src={imageSrc}
                  alt={title}
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    filter: "brightness(0.9)",
                  }}
                />
              ) : null}
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  background: "rgba(0, 0, 0, 0.45)",
                  gap: "12px",
                }}
              >
                <span
                  className="material-symbols-outlined"
                  data-testid="gallery-video-loading"
                  role="status"
                  aria-label="Loading video preview"
                  style={{
                    fontSize: "52px",
                    color: "#ffffff",
                    filter: "drop-shadow(0 4px 12px rgba(0,0,0,0.6))",
                    animation: "spin 1s linear infinite",
                  }}
                >
                  progress_activity
                </span>
                <span
                  style={{
                    color: "#ffffff",
                    fontSize: "13px",
                    fontFamily: "var(--pt-font-mono, monospace)",
                  }}
                >
                  Loading video preview…
                </span>
              </div>
            </>
          )}
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "0.875rem 1.25rem",
            background: "rgba(0, 0, 0, 0.25)",
          }}
        >
          <span
            style={{
              fontSize: "12px",
              color: "var(--pt-muted, #8b919d)",
              fontFamily: "var(--pt-font-mono, monospace)",
            }}
          >
            Deterministic MP4 · H.264 CRF 18
          </span>
          <div style={{ display: "flex", gap: "0.75rem" }}>
            <button
              type="button"
              className="pt-gallery-play"
              onClick={onDownload}
              style={{ padding: "0.4rem 0.8rem", fontSize: "12px" }}
            >
              <span className="material-symbols-outlined">download</span>
              <span>Download MP4</span>
            </button>
            <button
              type="button"
              className="pt-gallery-toggle-btn"
              onClick={onClose}
              style={{ padding: "0.4rem 0.8rem", fontSize: "12px" }}
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * GallerySurface — passive surface (role: component).
 * Surface-local view-model types only. No business logic, no domain calls.
 * States: empty / loaded — all prop-driven; search and view mode are
 * transient client state.
 */
export function GallerySurface(props: GallerySurfaceProps) {
  const {
    featured,
    recent,
    completedCount,
    loading,
    error,
    onDownloadError,
    initialActiveModalId,
  } = props;
  const { onPlay, onDownload, onRefresh, onClose } = props;
  const [query, setQuery] = useState("");
  const [view, setView] = useState<"grid" | "list">("grid");
  const [activeModalId, setActiveModalId] = useState<string | null>(null);
  const [downloadToast, setDownloadToast] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState(false);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const handleDownloadError = () => {
    setDownloadError(true);
    setDownloadToast("Download failed — try again");
    if (toastTimerRef.current !== null) {
      clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = setTimeout(() => {
      setDownloadToast(null);
      toastTimerRef.current = null;
    }, 5000);
    onDownloadError?.();
  };

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) {
        clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  const handleDownloadItem = (id: string) => {
    const title =
      featured?.id === id
        ? featured.title
        : (recent.find((r) => r.id === id)?.title ?? "Render");
    setDownloadError(false);
    setDownloadToast(`Downloading ${title}.mp4`);
    if (toastTimerRef.current !== null) {
      clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = setTimeout(() => {
      setDownloadToast(null);
      toastTimerRef.current = null;
    }, 3000);
    // Fire-and-forget download; errors surface through handleDownloadError
    // via the onDownloadError callback prop when the container rejects.
    onDownload(id).catch(() => handleDownloadError());
  };

  const activeModalItem = activeModalId
    ? featured?.id === activeModalId
      ? featured
      : (recent.find((r) => r.id === activeModalId) ?? null)
    : null;

  const needle = query.trim().toLowerCase();
  const visibleRecent = useMemo(
    () =>
      recent.filter(
        (item) => needle === "" || item.title.toLowerCase().includes(needle),
      ),
    [recent, needle],
  );
  const featuredVisible = useMemo(
    () =>
      featured !== null &&
      (needle === "" || featured.title.toLowerCase().includes(needle)),
    [featured, needle],
  );
  const isEmpty = featured === null && recent.length === 0;

  const handlePlayItem = (id: string) => {
    onPlay(id);
    setActiveModalId(id);
  };

  // Auto-open the play modal once on mount when a run id was handed over
  // (Queue completed-card navigation). Absent id → no auto-open.
  const initialModalRef = useRef(false);
  useEffect(() => {
    if (initialModalRef.current) return;
    initialModalRef.current = true;
    if (initialActiveModalId) {
      handlePlayItem(initialActiveModalId);
    }
  }, []);

  const handleCloseModal = () => {
    setActiveModalId(null);
    onClose?.();
  };

  return (
    <div className="pt-shell pt-gallery">
      <span className="pt-gallery-orb pt-gallery-orb-a" aria-hidden="true" />
      <span className="pt-gallery-orb pt-gallery-orb-b" aria-hidden="true" />
      <span className="pt-gallery-orb pt-gallery-orb-c" aria-hidden="true" />
      <span className="pt-gallery-radial" aria-hidden="true" />

      {activeModalItem ? (
        <VideoPlayerModal
          title={activeModalItem.title}
          imageSrc={activeModalItem.imageSrc}
          videoUrl={activeModalItem.videoUrl}
          onClose={handleCloseModal}
          onDownload={() => handleDownloadItem(activeModalItem.id)}
        />
      ) : null}

      {downloadToast ? (
        <div
          style={{
            position: "fixed",
            bottom: "2rem",
            right: "2rem",
            background: downloadError
              ? "rgba(180, 40, 40, 0.95)"
              : "rgba(16, 24, 38, 0.95)",
            border: downloadError
              ? "1px solid rgba(255, 100, 100, 0.3)"
              : "1px solid var(--pt-outline-variant, rgba(255, 255, 255, 0.15))",
            color: "#ffffff",
            padding: "0.75rem 1.25rem",
            borderRadius: "var(--pt-radius-md, 8px)",
            fontSize: "13px",
            fontFamily: "var(--pt-font-mono, monospace)",
            boxShadow: "0 8px 32px rgba(0, 0, 0, 0.5)",
            zIndex: 1000,
            display: "flex",
            alignItems: "center",
            gap: "10px",
          }}
          role={downloadError ? "alert" : "status"}
        >
          <span
            className="material-symbols-outlined"
            style={{
              color: downloadError ? "#ff6b6b" : "#10b981",
              fontSize: "18px",
            }}
          >
            {downloadError ? "error" : "download_done"}
          </span>
          {downloadToast}
        </div>
      ) : null}

      <main className="pt-main pt-gallery-main">
        {loading ? (
          <section
            className="pt-gallery-panel"
            role="status"
            aria-label="Loading renders"
          >
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: "0.5rem",
              }}
            >
              <span
                className="material-symbols-outlined"
                style={{
                  fontSize: "32px",
                  color: "var(--pt-primary, #6366f1)",
                }}
                aria-hidden="true"
              >
                autorenew
              </span>
              <p className="pt-gallery-panel-title" style={{ margin: 0 }}>
                Loading renders...
              </p>
            </div>
          </section>
        ) : error ? (
          <GalleryError error={error} onRefresh={onRefresh} />
        ) : isEmpty ? (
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
                onPlay={handlePlayItem}
                onDownload={handleDownloadItem}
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
                      onPlay={handlePlayItem}
                      onDownload={handleDownloadItem}
                    />
                  ))}
                </div>
              ) : (
                <div
                  style={{
                    padding: "2rem",
                    textAlign: "center",
                    color: "var(--pt-muted, #8b919d)",
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    gap: "0.75rem",
                  }}
                  role="status"
                >
                  <p className="pt-gallery-none" style={{ margin: 0 }}>
                    No renders match &quot;{query}&quot;.
                  </p>
                  <button
                    type="button"
                    className="pt-gallery-panel-btn"
                    onClick={() => setQuery("")}
                    style={{ fontSize: "12px", padding: "0.35rem 0.75rem" }}
                  >
                    Clear Search
                  </button>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
