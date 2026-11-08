import type {
  DashboardSnapshot,
  OutputMeta,
  RunResult,
} from "../../shared/api/taxonomy_shared_api_vo";
import type { ReactNode } from "react";
import { TERMINAL_STATES } from "../../shared/api/taxonomy_shared_state_constant";

/**
 * Gallery surface props. Pure data in, callbacks out. Consumes Taxonomy VOs
 * only — no Contract, Agent, or Capabilities imports (AES201 row 13, AES406).
 */
export interface GallerySurfaceProps {
  /** Canonical dashboard view-model from Taxonomy. Sole data source. */
  snapshot: DashboardSnapshot;
  /** Featured run override. Optional; the composition root decides which run is featured. */
  featuredRun?: RunResult | null;
  /** Recent renders list. Consumer pre-caps; surface renders what it receives. */
  recentRuns?: RunResult[] | null;
  /** Output meta per run, keyed by run_id. Consumer pre-caps; surface renders what it receives. */
  outputMetaByRun?: Record<string, OutputMeta | null>;
  onPlay: (runId: string) => void;
  onDownload: (runId: string) => void;
  onRefresh: () => void;
}

/** Presentational: classify an API state string as terminal. */
function isTerminalState(state: string): boolean {
  return TERMINAL_STATES.includes(state.toLowerCase());
}

/** Presentational: format byte size for display. */
function formatSize(bytes: number | null | undefined): string {
  if (
    bytes === null ||
    bytes === undefined ||
    !Number.isFinite(bytes) ||
    bytes < 0
  ) {
    return "—";
  }
  const units = ["B", "KiB", "MiB", "GiB", "TiB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return unit === 0
    ? `${value} ${units[unit]}`
    : `${value.toFixed(1)} ${units[unit]}`;
}

/** Presentational: format duration from total_frames / fps. */
function formatDuration(totalFrames: number, fps: number): string {
  if (!Number.isFinite(totalFrames) || !Number.isFinite(fps) || fps === 0) {
    return "—:—";
  }
  const seconds = totalFrames / fps;
  const minutes = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${minutes}:${String(secs).padStart(2, "0")}`;
}

/** GalleryShell — dock-and-workspace outer frame (header + body). */
function GalleryShell({
  children,
  header,
}: {
  children: ReactNode;
  header: ReactNode;
}) {
  return (
    <section className="gallery pt-shell" aria-label="Gallery">
      {header}
      <main className="pt-main">{children}</main>
    </section>
  );
}

/** FeaturedRenderCard — large card for the featured render (16/10 media). */
function FeaturedRenderCard({
  run,
  meta,
  onPlay,
  onDownload,
}: {
  run: RunResult | null;
  meta: OutputMeta | null;
  onPlay: (runId: string) => void;
  onDownload: (runId: string) => void;
}) {
  const hasVideo = run !== null && run.video_path !== null;
  const duration =
    run !== null ? formatDuration(run.total_frames, run.fps) : "—:—";
  const size =
    meta !== null ? formatSize(meta.size_bytes ?? meta.size ?? null) : "—";
  return (
    <article
      className="gallery__featured pt-glass-card"
      aria-label="Featured render"
    >
      <div
        className="gallery__media"
        style={{
          aspectRatio: "16 / 10",
          borderRadius: `var(--pt-radius-lg)`,
        }}
      >
        {hasVideo && run !== null && run.video_path !== null ? (
          <video
            className="gallery__media-video"
            controls
            preload="none"
            src={run.video_path}
          />
        ) : (
          <div className="gallery__media-placeholder" />
        )}
        <span className="gallery__duration" aria-label="Duration">
          {duration}
        </span>
      </div>
      <div className="gallery__meta">
        <p>{run !== null ? run.input_path : "—"}</p>
        <p>{size}</p>
        <p>{run !== null ? run.state : "—"}</p>
      </div>
      <div className="gallery__actions">
        {hasVideo && run !== null && (
          <button
            type="button"
            className="pt-glass"
            onClick={() => onPlay(run.run_id)}
            aria-label="Play featured render"
          >
            Play
          </button>
        )}
        {hasVideo && run !== null && (
          <button
            type="button"
            className="pt-glass"
            onClick={() => onDownload(run.run_id)}
            aria-label="Download featured render"
          >
            Download
          </button>
        )}
      </div>
    </article>
  );
}

/** RenderCard — individual card in the recent renders grid. */
function RenderCard({
  run,
  meta,
  onPlay,
  onDownload,
}: {
  run: RunResult;
  meta: OutputMeta | null;
  onPlay: (runId: string) => void;
  onDownload: (runId: string) => void;
}) {
  const hasVideo = run.video_path !== null;
  const duration = formatDuration(run.total_frames, run.fps);
  const size =
    meta !== null ? formatSize(meta.size_bytes ?? meta.size ?? null) : "—";
  return (
    <article
      className="gallery__card pt-glass-card"
      aria-label={`Render ${run.run_id}`}
    >
      <div
        className="gallery__media"
        style={{
          aspectRatio: "16 / 10",
          borderRadius: `var(--pt-radius-md)`,
        }}
      >
        {hasVideo ? (
          <video
            className="gallery__media-video"
            controls
            preload="none"
            src={run.video_path}
          />
        ) : (
          <div className="gallery__media-placeholder" />
        )}
        <span className="gallery__duration" aria-label="Duration">
          {duration}
        </span>
      </div>
      <div className="gallery__meta">
        <p>{run.input_path}</p>
        <p>{size}</p>
        <p>{run.state}</p>
      </div>
      <div className="gallery__actions">
        {hasVideo && (
          <button
            type="button"
            className="pt-glass"
            onClick={() => onPlay(run.run_id)}
            aria-label={`Play ${run.run_id}`}
          >
            Play
          </button>
        )}
        {hasVideo && (
          <button
            type="button"
            className="pt-glass"
            onClick={() => onDownload(run.run_id)}
            aria-label={`Download ${run.run_id}`}
          >
            Download
          </button>
        )}
      </div>
    </article>
  );
}

/** RecentRendersGrid — responsive grid of recent render cards. */
function RecentRendersGrid({
  runs,
  metaByRun,
  onPlay,
  onDownload,
}: {
  runs: RunResult[];
  metaByRun: Record<string, OutputMeta | null>;
  onPlay: (runId: string) => void;
  onDownload: (runId: string) => void;
}) {
  return (
    <section className="gallery__recent pt-grid">
      <h2 className="gallery__heading">Recent Renders</h2>
      <div className="gallery__grid">
        {runs.map((run) => {
          const meta = metaByRun[run.run_id] ?? null;
          return (
            <RenderCard
              key={run.run_id}
              run={run}
              meta={meta}
              onPlay={onPlay}
              onDownload={onDownload}
            />
          );
        })}
      </div>
    </section>
  );
}

/** GalleryEmpty — empty state panel. */
function GalleryEmpty({ onRefresh }: { onRefresh: () => void }) {
  return (
    <section
      className="gallery__empty pt-glass-card"
      role="status"
      aria-label="No completed renders"
    >
      <p className="gallery__empty-title">No completed renders yet</p>
      <p className="gallery__empty-hint">Render a PSD to see it appear here.</p>
      <button type="button" className="pt-glass" onClick={onRefresh}>
        Refresh
      </button>
    </section>
  );
}

/** GalleryLoading — skeleton/loading state panel. */
function GalleryLoading() {
  return (
    <section
      className="gallery__loading pt-glass-card"
      role="status"
      aria-label="Loading gallery"
    >
      <p className="gallery__loading-title">Loading renders…</p>
    </section>
  );
}

/** GalleryError — error state panel with retry action. */
function GalleryError({
  error,
  onRefresh,
}: {
  error: { code: string; message: string; stage: string } | null;
  onRefresh: () => void;
}) {
  return (
    <section
      className="gallery__error pt-glass-card"
      role="alert"
      aria-label="Gallery error"
    >
      <p className="gallery__error-title">Failed to load gallery</p>
      {error !== null && (
        <>
          <code>{error.code}</code>
          <p>{error.message}</p>
        </>
      )}
      <button type="button" className="pt-glass" onClick={onRefresh}>
        Retry
      </button>
    </section>
  );
}

/**
 * GallerySurface — passive surface (role: component).
 * Consumes Taxonomy VOs only. No business logic, no domain calls.
 * States: empty / loading / error / loaded — all prop-driven.
 */
export function GallerySurface(props: GallerySurfaceProps) {
  const {
    snapshot,
    featuredRun,
    recentRuns,
    outputMetaByRun,
    onPlay,
    onDownload,
    onRefresh,
  } = props;

  const isError = snapshot.error !== null;
  const isLoading =
    snapshot.starting === true ||
    (snapshot.progress !== null && !isTerminalState(snapshot.progress.stage));
  const runs = recentRuns ?? [];
  const isEmpty = snapshot.result === null && runs.length === 0;
  const isLoaded = !isError && !isLoading && !isEmpty;
  const featured = featuredRun ?? null;
  const metaByRun = outputMetaByRun ?? {};

  const header = (
    <header className="gallery__header pt-header">
      <h1 className="gallery__title">GALLERY</h1>
      <span className="gallery__count">{runs.length} completed</span>
    </header>
  );

  if (isError) {
    return (
      <GalleryShell header={header}>
        <GalleryError error={snapshot.error} onRefresh={onRefresh} />
      </GalleryShell>
    );
  }

  if (isLoading) {
    return (
      <GalleryShell header={header}>
        <GalleryLoading />
      </GalleryShell>
    );
  }

  if (isEmpty) {
    return (
      <GalleryShell header={header}>
        <GalleryEmpty onRefresh={onRefresh} />
      </GalleryShell>
    );
  }

  return (
    <GalleryShell header={header}>
      {featured !== null && (
        <FeaturedRenderCard
          run={featured}
          meta={metaByRun[featured.run_id] ?? null}
          onPlay={onPlay}
          onDownload={onDownload}
        />
      )}
      <RecentRendersGrid
        runs={runs}
        metaByRun={metaByRun}
        onPlay={onPlay}
        onDownload={onDownload}
      />
    </GalleryShell>
  );
}
