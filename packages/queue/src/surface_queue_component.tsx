/**
 * Passive surface component — queue page.
 *
 * Renders the queue page standalone with mock data. Surface-local types
 * replace the deleted Taxonomy VOs so this surface has zero cross-package
 * type dependencies.
 */

import { useState, useEffect, useRef, type ReactNode } from "react";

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
  /** Optional handler invoked with the PSD chosen through the Add PSD picker. */
  readonly onAddPsd?: (file: File) => void;
  /** Optional handler that drops a queued record; absent → falls back to onCancel. */
  readonly onRemoveQueued?: (id: string) => void;
  /** Optional handler that navigates to the Gallery for a completed run. */
  readonly onViewInGallery?: (itemId: string) => void;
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

/** Page head: title, live status pill, and the primary Add PSD action. */
function QueuePageHead({
  activeCount,
  onAddPsd,
}: {
  activeCount: number;
  onAddPsd?: (file: File) => void;
}) {
  const addInputRef = useRef<HTMLInputElement>(null);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      onAddPsd?.(file);
    }
    e.target.value = "";
  };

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
      <input
        type="file"
        ref={addInputRef}
        style={{ display: "none" }}
        accept=".psd"
        onChange={handleInputChange}
        aria-hidden="true"
        data-testid="pt-queue-add-input"
      />
      <button
        type="button"
        className="pt-queue-add"
        onClick={() => addInputRef.current?.click()}
        aria-label="Add PSD to queue"
        title="Add PSD to queue"
        data-testid="pt-queue-add"
      >
        <span className="material-symbols-outlined" aria-hidden="true">
          add
        </span>
        <span>Add PSD</span>
      </button>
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
  isPaused = false,
}: {
  run: RunHandle;
  progress: ProgressSnapshot | null;
  imageSrc?: string;
  onPause: (runId: string) => void;
  onCancel: (runId: string) => void;
  isPaused?: boolean;
}) {
  const percent = progress?.percent ?? 0;
  const clampedPercent = Math.min(Math.max(percent, 0), 100);
  const stage = progress !== null ? progress.stage : run.state;

  return (
    <div className="pt-queue-card">
      <span className="pt-queue-card-glow" aria-hidden="true" />

      <div className="pt-queue-card-head">
        <span className="pt-queue-live">
          <span
            className="pt-queue-live-dot"
            aria-hidden="true"
            style={{
              backgroundColor: isPaused ? "#f59e0b" : undefined,
              boxShadow: isPaused ? "none" : undefined,
            }}
          />
          {isPaused ? "PAUSED" : "PROCESSING"}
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
                aria-label={isPaused ? "Resume render" : "Pause render"}
                title={isPaused ? "Resume" : "Pause"}
                onClick={() => onPause(run.run_id)}
              >
                <span className="material-symbols-outlined" aria-hidden="true">
                  {isPaused ? "play_arrow" : "pause"}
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

function QueuedRow({
  item,
  onRemove,
}: {
  item: QueuedItem;
  onRemove: (id: string) => void;
}) {
  const [removing, setRemoving] = useState(false);

  const handleCancel = () => {
    if (removing) return;
    setRemoving(true);
    setTimeout(() => {
      onRemove(item.id);
    }, 260);
  };

  return (
    <div
      className="pt-queue-row"
      style={{
        opacity: removing ? 0 : 1,
        transform: removing ? "translateX(16px)" : "translateX(0)",
        transition: "opacity 0.25s ease, transform 0.25s ease",
      }}
    >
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
      <button
        type="button"
        className="pt-queue-icon-btn"
        aria-label={`Cancel queued item ${basename(item.inputPath)}`}
        title="Remove from queue"
        onClick={handleCancel}
        disabled={removing}
      >
        <span className="material-symbols-outlined" aria-hidden="true">
          close
        </span>
      </button>
    </div>
  );
}

function CompletedCard({
  item,
  onDownload,
  onViewInGallery,
}: {
  item: CompletedItem;
  onDownload: (itemId: string) => void;
  onViewInGallery?: (itemId: string) => void;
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
        <button
          type="button"
          className="pt-queue-done-name"
          onClick={() => onViewInGallery?.(item.id)}
          aria-label={`View ${name} in gallery`}
          title="View in Gallery"
          data-testid="pt-queue-done-view"
          style={{
            background: "none",
            border: "none",
            padding: 0,
            font: "inherit",
            color: "inherit",
            cursor: "pointer",
            textAlign: "left",
          }}
        >
          {name}
        </button>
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

function QueueBannerHead({
  icon,
  title,
  aside,
}: {
  icon: string;
  title: string;
  aside?: ReactNode;
}) {
  return (
    <div className="pt-queue-banner-head">
      <span className="material-symbols-outlined" aria-hidden="true">
        {icon}
      </span>
      <h2 className="pt-queue-banner-title">{title}</h2>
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
  onAddPsd,
  onRemoveQueued,
  onViewInGallery,
  activeImageSrc,
  ariaLabelActive,
  ariaLabelQueued,
  ariaLabelCompleted,
}: QueueSurfaceProps) {
  const [pausedRunIds, setPausedRunIds] = useState<Set<string>>(new Set());
  const [visibleQueued, setVisibleQueued] =
    useState<readonly QueuedItem[]>(queued);
  const [visibleCompleted, setVisibleCompleted] =
    useState<readonly CompletedItem[]>(completed);

  // Sync state with props so parent rerenders or transitions (idle -> active -> completed) propagate cleanly
  useEffect(() => {
    setVisibleQueued(queued);
  }, [queued]);

  useEffect(() => {
    setVisibleCompleted(completed);
  }, [completed]);

  const activeCount = active.run !== null ? 1 : 0;

  const handleTogglePause = (runId: string) => {
    setPausedRunIds((prev) => {
      const next = new Set(prev);
      if (next.has(runId)) {
        next.delete(runId);
      } else {
        next.add(runId);
      }
      return next;
    });
    onPause(runId);
  };

  const handleRemoveQueued = (id: string) => {
    setVisibleQueued((prev) => {
      const next = prev.filter((q) => q.id !== id);
      // Also reindex positions
      return next.map((q, idx) => ({ ...q, position: idx + 1 }));
    });
    if (onRemoveQueued) {
      onRemoveQueued(id);
    } else {
      onCancel(id);
    }
  };

  const handleClearCompleted = () => {
    setVisibleCompleted([]);
  };

  return (
    <div className="pt-shell pt-queue">
      <span className="pt-queue-orb pt-queue-orb-a" aria-hidden="true" />
      <span className="pt-queue-orb pt-queue-orb-b" aria-hidden="true" />
      <span className="pt-queue-orb pt-queue-orb-c" aria-hidden="true" />

      <main className="pt-queue-main">
        <div className="pt-queue-body">
          <QueuePageHead activeCount={activeCount} onAddPsd={onAddPsd} />

          <section
            className="pt-queue-banner"
            aria-label={ariaLabelQueued ?? "Queued renders"}
          >
            <QueueBannerHead icon="hourglass_top" title="Queued" />
            <div className="pt-queue-scroll pt-glass-scrollbar">
              {visibleQueued.length > 0 ? (
                <div className="pt-queue-panel">
                  {visibleQueued.map((item) => (
                    <QueuedRow
                      key={item.id}
                      item={item}
                      onRemove={handleRemoveQueued}
                    />
                  ))}
                </div>
              ) : (
                <div className="pt-queue-card pt-queue-card-idle">
                  <p className="pt-queue-empty">No queued renders.</p>
                </div>
              )}
            </div>
          </section>

          <section
            className="pt-queue-banner pt-queue-banner-active"
            aria-label={ariaLabelActive ?? "Active processing"}
          >
            <QueueBannerHead icon="bolt" title="Active" />
            <div className="pt-queue-scroll pt-glass-scrollbar">
              {active.run !== null ? (
                <ActiveProcessing
                  run={active.run}
                  progress={active.progress}
                  imageSrc={activeImageSrc}
                  onPause={handleTogglePause}
                  onCancel={onCancel}
                  isPaused={pausedRunIds.has(active.run.run_id)}
                />
              ) : (
                <div className="pt-queue-card pt-queue-card-idle">
                  <p className="pt-queue-empty">No active render.</p>
                </div>
              )}
            </div>
          </section>

          <section
            className="pt-queue-banner"
            aria-label={ariaLabelCompleted ?? "Completed renders"}
          >
            <QueueBannerHead
              icon="check_circle"
              title="Completed"
              aside={
                <div className="pt-queue-banner-actions">
                  {visibleCompleted.length > 0 ? (
                    <button
                      type="button"
                      className="pt-queue-banner-clear"
                      aria-label={`Clear ${visibleCompleted.length} completed render${visibleCompleted.length === 1 ? "" : "s"}`}
                      onClick={handleClearCompleted}
                    >
                      Clear ({visibleCompleted.length})
                    </button>
                  ) : null}
                  <a className="pt-queue-viewall" href="#gallery">
                    View All →
                  </a>
                </div>
              }
            />
            <div className="pt-queue-scroll pt-glass-scrollbar">
              {visibleCompleted.length > 0 ? (
                <div className="pt-queue-done-grid">
                  {visibleCompleted.map((item) => (
                    <CompletedCard
                      key={item.id}
                      item={item}
                      onDownload={onDownload ?? (() => undefined)}
                      onViewInGallery={onViewInGallery}
                    />
                  ))}
                </div>
              ) : (
                <div className="pt-queue-card pt-queue-card-idle">
                  <p className="pt-queue-empty">No completed renders.</p>
                </div>
              )}
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
