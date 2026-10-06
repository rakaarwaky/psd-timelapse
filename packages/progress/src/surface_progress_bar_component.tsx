import type { DashboardController } from "../../shared/src/taxonomy_shared_api_vo";

/**
 * FR-005: progress mirrors the API snapshot verbatim (stage, current/total,
 * percent, message). The dashboard computes no progress model of its own;
 * the bar width is just the API's percent.
 */
export function ProgressPanel({ ctrl }: { ctrl: DashboardController }) {
  const { progress } = ctrl;
  if (ctrl.run === null) {
    return (
      <section className="panel" aria-label="Progress">
        <h2>Progress</h2>
        <p className="hint">
          No run started yet. Progress polling begins after a render starts.
        </p>
      </section>
    );
  }
  return (
    <section className="panel" aria-label="Progress">
      <h2>Progress</h2>
      <p>
        Run <code>{ctrl.run.run_id}</code> — state{" "}
        <strong>{ctrl.run.state}</strong>
      </p>
      {progress === null ? (
        <p role="status" className="hint">
          Waiting for first progress snapshot…
        </p>
      ) : (
        <>
          <div
            className="progress-track"
            role="progressbar"
            aria-label="Render progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress.percent}
            aria-valuetext={`${progress.percent}%: ${progress.message}`}
          >
            <div
              className="progress-fill"
              style={{
                width: `${Math.min(Math.max(progress.percent, 0), 100)}%`,
              }}
            />
          </div>
          <p className="progress-text" role="status">
            {progress.stage} · {progress.percent}%
            {progress.total > 0
              ? ` (${progress.current}/${progress.total})`
              : ""}{" "}
            · {progress.message}
          </p>
        </>
      )}
      {ctrl.progressWarning !== null && (
        <p className="warn" role="status">
          {ctrl.progressWarning}
        </p>
      )}
    </section>
  );
}
