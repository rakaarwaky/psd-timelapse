import type {
  ProgressSnapshot,
  RunHandle,
} from "../../shared/api/taxonomy_shared_api_vo";
import "../../shared/common/styles.css";

/** Surface-local view-model types (not persisted taxonomy VOs). */
export interface QueuedItem {
  readonly id: string;
  readonly inputPath: string;
  readonly sizeBytes?: number;
  readonly position: number;
}

export interface CompletedItem {
  readonly id: string;
  readonly inputPath: string;
  readonly outputPath?: string;
  readonly sizeBytes?: number;
  readonly durationSeconds: number;
}

export interface QueueSurfaceProps {
  readonly active: { run: RunHandle | null; progress: ProgressSnapshot | null };
  readonly queued: readonly QueuedItem[];
  readonly completed: readonly CompletedItem[];
  readonly onPause: (runId: string) => void;
  readonly onCancel: (runId: string) => void;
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

function QueueHeader({ activeCount }: { activeCount: number }) {
  return (
    <header
      className="pt-header pt-glass"
      style={{
        display: "flex",
        alignItems: "center",
        padding: "0 1.5rem",
        zIndex: 30,
      }}
    >
      <span
        style={{
          fontWeight: 700,
          letterSpacing: "0.05em",
          fontSize: "0.875rem",
        }}
      >
        TIMELAPSE STUDIO
      </span>
      <span
        style={{
          marginLeft: "auto",
          fontSize: "0.75rem",
          fontFamily: "var(--pt-font-mono)",
        }}
      >
        {activeCount > 0 ? `${activeCount} Active` : "Idle"}
      </span>
    </header>
  );
}

function ActiveProcessing({
  run,
  progress,
  onPause,
  onCancel,
}: {
  run: RunHandle;
  progress: ProgressSnapshot | null;
  onPause: (runId: string) => void;
  onCancel: (runId: string) => void;
}) {
  const percent = progress?.percent ?? 0;
  const clampedPercent = Math.min(Math.max(percent, 0), 100);

  return (
    <div
      className="pt-glass-card"
      style={{ borderRadius: "1rem", padding: "1.25rem" }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.5rem",
          marginBottom: "0.75rem",
        }}
      >
        <span
          style={{
            display: "inline-block",
            width: 8,
            height: 8,
            borderRadius: "50%",
            background: "var(--pt-primary-container)",
          }}
        />
        <span
          style={{
            fontSize: "0.75rem",
            fontWeight: 600,
            letterSpacing: "0.05em",
          }}
        >
          PROCESSING
        </span>
        <span
          style={{
            marginLeft: "auto",
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
          }}
        >
          {clampedPercent}%
        </span>
      </div>

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.75rem",
          marginBottom: "0.75rem",
        }}
      >
        <span
          style={{
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.875rem",
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
            flex: 1,
          }}
        >
          {basename(run.input_path)}
        </span>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button
            type="button"
            className="pt-glass"
            style={{
              minWidth: "var(--pt-touch-target)",
              minHeight: "var(--pt-touch-target)",
              borderRadius: "var(--pt-radius-lg)",
              cursor: "pointer",
              background: "transparent",
              color: "var(--pt-on-surface)",
            }}
            aria-label="Pause render"
            onClick={() => onPause(run.run_id)}
          >
            Pause
          </button>
          <button
            type="button"
            className="pt-glass"
            style={{
              minWidth: "var(--pt-touch-target)",
              minHeight: "var(--pt-touch-target)",
              borderRadius: "var(--pt-radius-lg)",
              cursor: "pointer",
              background: "transparent",
              color: "var(--pt-on-surface)",
            }}
            aria-label="Cancel render"
            onClick={() => onCancel(run.run_id)}
          >
            Cancel
          </button>
        </div>
      </div>

      <div
        role="progressbar"
        aria-label="Render progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clampedPercent}
        aria-valuetext={
          progress
            ? `${clampedPercent}%: ${progress.message}`
            : `${clampedPercent}%`
        }
        style={{
          height: 8,
          background: "rgba(0,0,0,0.5)",
          borderRadius: "var(--pt-radius-full)",
          overflow: "hidden",
          marginBottom: "0.5rem",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${clampedPercent}%`,
            background: "var(--pt-primary-container)",
            borderRadius: "var(--pt-radius-full)",
            transition: `width var(--pt-duration-base) var(--pt-ease)`,
          }}
        />
      </div>

      {progress !== null && (
        <p
          role="status"
          style={{
            margin: 0,
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
            color: "var(--pt-on-surface-dim)",
          }}
        >
          Frame {progress.current} / {progress.total} · {progress.message}
        </p>
      )}
    </div>
  );
}

function QueuedItemRow({ item }: { item: QueuedItem }) {
  return (
    <div
      className="pt-glass"
      style={{
        borderRadius: "var(--pt-radius-xl)",
        padding: "0.75rem 0.875rem",
        display: "flex",
        alignItems: "center",
        gap: "0.75rem",
      }}
    >
      <span
        style={{
          fontFamily: "var(--pt-font-mono)",
          fontSize: "0.75rem",
          fontWeight: 600,
          minWidth: "1.5rem",
        }}
      >
        {String(item.position).padStart(2, "0")}
      </span>
      <span
        style={{
          fontFamily: "var(--pt-font-mono)",
          fontSize: "0.75rem",
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
          flex: 1,
        }}
      >
        {basename(item.inputPath)}
      </span>
      {item.sizeBytes !== undefined && (
        <span
          style={{
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
            color: "var(--pt-on-surface-dim)",
          }}
        >
          {formatBytes(item.sizeBytes)}
        </span>
      )}
    </div>
  );
}

function CompletedItemCard({ item }: { item: CompletedItem }) {
  return (
    <div
      className="pt-glass-card"
      style={{
        borderRadius: "var(--pt-radius-xl)",
        padding: "0.875rem",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
      }}
    >
      <div style={{ overflow: "hidden", flex: 1, marginRight: "0.5rem" }}>
        <p
          style={{
            margin: 0,
            fontFamily: "var(--pt-font-mono)",
            fontSize: "0.75rem",
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
          }}
        >
          {basename(item.inputPath)}
        </p>
        <p
          style={{
            margin: 0,
            fontSize: "0.75rem",
            color: "var(--pt-on-surface-dim)",
          }}
        >
          {formatDuration(item.durationSeconds)}
          {item.sizeBytes !== undefined
            ? ` · ${formatBytes(item.sizeBytes)}`
            : ""}
        </p>
      </div>
      <button
        type="button"
        className="pt-glass"
        disabled={item.outputPath === undefined}
        style={{
          minWidth: "var(--pt-touch-target)",
          minHeight: "var(--pt-touch-target)",
          borderRadius: "var(--pt-radius-lg)",
          cursor: item.outputPath !== undefined ? "pointer" : "not-allowed",
          background: "transparent",
          color:
            item.outputPath !== undefined
              ? "var(--pt-primary)"
              : "var(--pt-muted)",
          opacity: item.outputPath !== undefined ? 1 : 0.45,
        }}
        aria-label={`Download ${basename(item.inputPath)}`}
      >
        Download
      </button>
    </div>
  );
}

export function QueueSurface({
  active,
  queued,
  completed,
  onPause,
  onCancel,
  ariaLabelActive,
  ariaLabelQueued,
  ariaLabelCompleted,
}: QueueSurfaceProps) {
  const activeCount = active.run !== null ? 1 : 0;

  return (
    <div className="pt-shell" style={{ minHeight: "100vh" }}>
      <QueueHeader activeCount={activeCount} />

      <section
        className="pt-main"
        style={{ maxWidth: 1240, margin: "0 auto", padding: "5rem 1rem 2rem" }}
      >
        <section aria-label={ariaLabelActive ?? "Active processing"}>
          <h2
            style={{
              fontSize: "0.95rem",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              color: "var(--pt-on-surface-variant)",
              marginBottom: "0.75rem",
            }}
          >
            Active Processing
          </h2>
          {active.run !== null ? (
            <ActiveProcessing
              run={active.run}
              progress={active.progress}
              onPause={onPause}
              onCancel={onCancel}
            />
          ) : (
            <p style={{ color: "var(--pt-muted)", fontSize: "0.875rem" }}>
              No active render.
            </p>
          )}
        </section>

        <section
          aria-label={ariaLabelQueued ?? "Queued renders"}
          style={{ marginTop: "1.5rem" }}
        >
          <h2
            style={{
              fontSize: "0.95rem",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              color: "var(--pt-on-surface-variant)",
              marginBottom: "0.75rem",
            }}
          >
            Queued
          </h2>
          {queued.length > 0 ? (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "0.5rem",
              }}
            >
              {queued.map((item) => (
                <QueuedItemRow key={item.id} item={item} />
              ))}
            </div>
          ) : (
            <p style={{ color: "var(--pt-muted)", fontSize: "0.875rem" }}>
              No queued renders.
            </p>
          )}
        </section>

        <section
          aria-label={ariaLabelCompleted ?? "Completed renders"}
          style={{ marginTop: "1.5rem" }}
        >
          <h2
            style={{
              fontSize: "0.95rem",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              color: "var(--pt-on-surface-variant)",
              marginBottom: "0.75rem",
            }}
          >
            Completed
          </h2>
          {completed.length > 0 ? (
            <div className="pt-grid">
              {completed.map((item) => (
                <CompletedItemCard key={item.id} item={item} />
              ))}
            </div>
          ) : (
            <p style={{ color: "var(--pt-muted)", fontSize: "0.875rem" }}>
              No completed renders.
            </p>
          )}
        </section>
      </section>
    </div>
  );
}
