import type { DashboardController } from "@shared/taxonomy_shared_api_vo";

/**
 * FR-004 / FR-007 / FR-009: start, cancel, retry.
 * Start is disabled unless the API reports idle/terminal state, inspection is
 * valid, and no request or run is in flight (single-flight, no double submit).
 */
export function RunControls({ ctrl }: { ctrl: DashboardController }) {
  const runTerminal = ctrl.run !== null && !ctrl.runActive;
  return (
    <section className="panel" aria-label="Run controls">
      <h2>Run controls</h2>
      <div className="controls">
        <button
          type="button"
          className="primary"
          onClick={() => void ctrl.start()}
          disabled={!ctrl.canStart || ctrl.busyAction !== null}
        >
          {ctrl.starting ? "Starting…" : "Start render"}
        </button>
        {ctrl.runActive && (
          <button
            type="button"
            onClick={() => void ctrl.cancel()}
            disabled={ctrl.busyAction !== null}
          >
            {ctrl.busyAction === "cancel" ? "Cancelling…" : "Cancel render"}
          </button>
        )}
        {ctrl.run !== null && runTerminal && (
          <button
            type="button"
            onClick={() => void ctrl.retry()}
            disabled={ctrl.busyAction !== null}
          >
            {ctrl.busyAction === "retry" ? "Retrying…" : "Retry render"}
          </button>
        )}
      </div>
      {!ctrl.canStart && ctrl.startBlockedReason !== null && (
        <p className="hint" role="status">
          {ctrl.startBlockedReason}
        </p>
      )}
    </section>
  );
}
