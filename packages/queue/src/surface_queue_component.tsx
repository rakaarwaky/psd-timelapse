/**
 * Passive surface component — queue page.
 *
 * Renders the queue page standalone with mock data. Surface-local types
 * replace the deleted Taxonomy VOs so this surface has zero cross-package
 * type dependencies.
 */

import type { ReactNode } from "react";

/** Surface-local run handle (replaces Taxonomy RunHandle). */
export interface RunHandle {
  readonly run_id: string;
  readonly state: string;
  readonly input_path: string;
}

/** Surface-local progress snapshot (replaces Taxonomy ProgressSnapshot). */
export interface ProgressSnapshot {
  readonly run_id: string;
  readonly stage: string;
  readonly current: number;
  readonly total: number;
  readonly percent: number;
  readonly message: string;
}

/** Surface-local view-model types (not persisted taxonomy VOs). */
export interface QueuedItem {
  readonly id: string;
  readonly inputPath: string;
  readonly sizeBytes?: number;
  readonly position: number;
  /** Optional artwork for the row thumbnail; absent → monogram tile. */
  readonly imageSrc?: string;
}

export interface CompletedItem {
  readonly id: string;
  readonly inputPath: string;
  readonly outputPath?: string;
  readonly sizeBytes?: number;
  readonly durationSeconds: number;
  /** Optional artwork for the card thumbnail; absent → monogram tile. */
  readonly imageSrc?: string;
}

export interface QueueSurfaceProps {
  readonly active: { run: RunHandle | null; progress: ProgressSnapshot | null };
  readonly queued: readonly QueuedItem[];
  readonly completed: readonly CompletedItem[];
  readonly onPause: (runId: string) => void;
  readonly onCancel: (runId: string) => void;
  /** Optional download handler for completed renders; absent → inert action. */
  readonly onDownload?: (itemId: string) => void;
  /** Artwork for the active card thumbnail; absent → monogram tile. */
  readonly activeImageSrc?: string;
  readonly ariaLabelActive?: string;
  readonly ariaLabelQueued?: string;
  readonly ariaLabelCompleted?: string;
}

function basename(filePath: string): string {
  const idx = Math.max(filePath.lastIndexOf("/"), filePath.lastIndexOf("\\"));
  return idx >= 0 ? filePath.slice(idx + 1) : filePath;
}

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return String(bytes);
  const units = ["B", "KiB", "MiB", "GiB", "TiB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${unit === 0 ? value : value.toFixed(1)} ${units[unit]}`;
}

function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

const NAV_LINKS: readonly {
  readonly label: string;
  readonly href: string;
  readonly current?: boolean;
}[] = [
  { label: "Home", href: "#" },
  { label: "Studio", href: "#studio" },
  { label: "Queue", href: "#queue", current: true },
  { label: "Gallery", href: "#gallery" },
];

/** Fixed glass header: brand mark, capsule nav with the queue badge, user chip. */
function QueueHeader() {
  return (
    <header className="pt-queue-header">
      <a className="pt-queue-brand" href="#" aria-label="Timelapse Studio home">
        <span className="pt-queue-brand-mark" aria-hidden="true">
          <span className="material-symbols-outlined">motion_photos_on</span>
        </span>
        <span className="pt-queue-brand-name">TIMELAPSE STUDIO</span>
      </a>

      <nav className="pt-queue-nav" aria-label="Primary">
        {NAV_LINKS.map((link) => (
          <a
            key={link.label}
            className="pt-queue-nav-link"
            href={link.href}
            aria-current={link.current === true ? "page" : undefined}
          >
            <span>{link.label}</span>
            {link.current === true && (
              <span className="pt-queue-nav-badge">2</span>
            )}
          </a>
        ))}
      </nav>

      <div className="pt-queue-user" aria-label="Signed in as Devin Atelier">
        <span className="pt-queue-user-avatar" aria-hidden="true">
          DA
        </span>
        <span className="pt-queue-user-name">Devin Atelier</span>
      </div>
    </header>
  );
}

/** Page head: title, live status pill, and the primary Add PSD action. */
function QueuePageHead({ activeCount }: { activeCount: number }) {
  return (
    <div className="pt-queue-head">
      <div className="pt-queue-head-left">
        <span
          className="material-symbols-outlined pt-queue-head-icon"
          aria-hidden="true"
        >
          layers
        </span>
        <h1 className="pt-queue-title">RENDER QUEUE</h1>
        <span className="pt-queue-head-sep" aria-hidden="true">
          •
        </span>
        <span className="pt-queue-status">
          <span className="pt-queue-status-dot" aria-hidden="true" />
          {activeCount > 0 ? `${activeCount} Active` : "Idle"}
        </span>
      </div>
      <a className="pt-queue-add" href="#studio">
        <span className="material-symbols-outlined" aria-hidden="true">
          add
        </span>
        <span>Add PSD</span>
      </a>
    </div>
  );
}

/** Thumbnail slot: artwork when the caller supplies one, monogram otherwise. */
function QueueThumb({ imageSrc, alt }: { imageSrc?: string; alt: string }) {
  return (
    <div className="pt-queue-thumb">
      {imageSrc !== undefined ? (
        <img className="pt-queue-thumb-img" src={imageSrc} alt={alt} />
      ) : (
        <span className="pt-queue-thumb-mono" aria-hidden="true">
          Ps
        </span>
      )}
    </div>
  );
}

function ActiveProcessing({
  run,
  progress,
  imageSrc,
  onPause,
  onCancel,
}: {
  run: RunHandle;
  progress: ProgressSnapshot | null;
  imageSrc?: string;
  onPause: (runId: string) => void;
  onCancel: (runId: string) => void;
}) {
  const percent = progress?.percent ?? 0;
  const clampedPercent = Math.min(Math.max(percent, 0), 100);
  const stage = progress !== null ? progress.stage : run.state;

  return (
    <div className="pt-queue-card">
      <span className="pt-queue-card-glow" aria-hidden="true" />

      <div className="pt-queue-card-head">
        <span className="pt-queue-live">
          <span className="pt-queue-live-dot" aria-hidden="true" />
          PROCESSING
        </span>
        <span className="pt-queue-card-stats">
          <strong>{clampedPercent}%</strong>
          <span className="pt-queue-card-stats-sep" aria-hidden="true">
            •
          </span>
          <span className="pt-queue-card-stage">{stage}</span>
        </span>
      </div>

      <div className="pt-queue-card-body">
        <QueueThumb imageSrc={imageSrc} alt={basename(run.input_path)} />

        <div className="pt-queue-card-detail">
          <div className="pt-queue-card-top">
            <div className="pt-queue-card-ident">
              <h2 className="pt-queue-filename">{basename(run.input_path)}</h2>
              <span className="pt-queue-res">1080p</span>
            </div>
            <div className="pt-queue-card-actions">
              <button
                type="button"
                className="pt-queue-icon-btn"
                aria-label="Pause render"
                title="Pause"
                onClick={() => onPause(run.run_id)}
              >
                <span className="material-symbols-outlined" aria-hidden="true">
                  pause
                </span>
              </button>
              <button
                type="button"
                className="pt-queue-icon-btn"
                aria-label="Cancel render"
                title="Cancel"
                onClick={() => onCancel(run.run_id)}
              >
                <span className="material-symbols-outlined" aria-hidden="true">
                  close
                </span>
              </button>
            </div>
          </div>

          <div
            className="pt-queue-progress"
            role="progressbar"
            aria-label="Render progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={clampedPercent}
            aria-valuetext={
              progress !== null
                ? `${clampedPercent}%: ${progress.message}`
                : `${clampedPercent}%`
            }
          >
            <span
              className="pt-queue-progress-fill"
              style={{ width: `${clampedPercent}%` }}
            />
          </div>

          <div className="pt-queue-telemetry">
            <span>
              Frame {progress !== null ? progress.current : 0} /{" "}
              {progress !== null ? progress.total : 0}
            </span>
            <span>{progress !== null ? progress.message : stage}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function QueuedRow({ item }: { item: QueuedItem }) {
  return (
    <div className="pt-queue-row">
      <span className="pt-queue-row-index">
        {String(item.position).padStart(2, "0")}
      </span>
      {item.imageSrc !== undefined ? (
        <img
          className="pt-queue-row-art"
          src={item.imageSrc}
          alt={basename(item.inputPath)}
        />
      ) : (
        <span className="pt-queue-row-mono" aria-hidden="true">
          Ps
        </span>
      )}
      <span className="pt-queue-row-name">{basename(item.inputPath)}</span>
      {item.sizeBytes !== undefined && (
        <span className="pt-queue-chip">{formatBytes(item.sizeBytes)}</span>
      )}
    </div>
  );
}

function CompletedCard({
  item,
  onDownload,
}: {
  item: CompletedItem;
  onDownload: (itemId: string) => void;
}) {
  const name = basename(item.inputPath);
  return (
    <div className="pt-queue-done">
      {item.imageSrc !== undefined ? (
        <img className="pt-queue-done-art" src={item.imageSrc} alt={name} />
      ) : (
        <span className="pt-queue-done-mono" aria-hidden="true">
          Ps
        </span>
      )}
      <div className="pt-queue-done-body">
        <span className="pt-queue-done-name">{name}</span>
        <span className="pt-queue-done-meta">
          {formatDuration(item.durationSeconds)}
          {item.sizeBytes !== undefined
            ? ` · ${formatBytes(item.sizeBytes)}`
            : ""}
        </span>
      </div>
      <button
        type="button"
        className="pt-queue-icon-btn"
        disabled={item.outputPath === undefined}
        title="Download Video"
        aria-label={`Download ${name}`}
        onClick={() => onDownload(item.id)}
      >
        <span className="material-symbols-outlined" aria-hidden="true">
          download
        </span>
      </button>
    </div>
  );
}

function QueueSectionHead({
  icon,
  title,
  aside,
}: {
  icon: string;
  title: string;
  aside?: ReactNode;
}) {
  return (
    <div className="pt-queue-section-head">
      <span className="material-symbols-outlined" aria-hidden="true">
        {icon}
      </span>
      <h2 className="pt-queue-section-title">{title}</h2>
      {aside}
    </div>
  );
}

export function QueueSurface({
  active,
  queued,
  completed,
  onPause,
  onCancel,
  onDownload,
  activeImageSrc,
  ariaLabelActive,
  ariaLabelQueued,
  ariaLabelCompleted,
}: QueueSurfaceProps) {
  const activeCount = active.run !== null ? 1 : 0;

  return (
    <div className="pt-shell pt-queue">
      <span className="pt-queue-orb pt-queue-orb-a" aria-hidden="true" />
      <span className="pt-queue-orb pt-queue-orb-b" aria-hidden="true" />
      <span className="pt-queue-orb pt-queue-orb-c" aria-hidden="true" />

      <QueueHeader />

      <main className="pt-main pt-queue-main">
        <div className="pt-queue-body">
          <QueuePageHead activeCount={activeCount} />

          <section
            className="pt-queue-section"
            aria-label={ariaLabelActive ?? "Active processing"}
          >
            {active.run !== null ? (
              <ActiveProcessing
                run={active.run}
                progress={active.progress}
                imageSrc={activeImageSrc}
                onPause={onPause}
                onCancel={onCancel}
              />
            ) : (
              <div className="pt-queue-card pt-queue-card-idle">
                <p className="pt-queue-empty">No active render.</p>
              </div>
            )}
          </section>

          <section
            className="pt-queue-section"
            aria-label={ariaLabelQueued ?? "Queued renders"}
          >
            <QueueSectionHead icon="hourglass_top" title="Queued" />
            {queued.length > 0 ? (
              <div className="pt-queue-panel">
                {queued.map((item) => (
                  <QueuedRow key={item.id} item={item} />
                ))}
              </div>
            ) : (
              <div className="pt-queue-card pt-queue-card-idle">
                <p className="pt-queue-empty">No queued renders.</p>
              </div>
            )}
          </section>

          <section
            className="pt-queue-section"
            aria-label={ariaLabelCompleted ?? "Completed renders"}
          >
            <QueueSectionHead
              icon="check_circle"
              title="Completed"
              aside={
                <a className="pt-queue-viewall" href="#gallery">
                  View All →
                </a>
              }
            />
            {completed.length > 0 ? (
              <div className="pt-queue-done-grid">
                {completed.map((item) => (
                  <CompletedCard
                    key={item.id}
                    item={item}
                    onDownload={onDownload ?? (() => undefined)}
                  />
                ))}
              </div>
            ) : (
              <div className="pt-queue-card pt-queue-card-idle">
                <p className="pt-queue-empty">No completed renders.</p>
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
