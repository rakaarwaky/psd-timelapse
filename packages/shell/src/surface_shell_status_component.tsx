import { useEffect, useRef } from "react";
import type {
  HealthView,
  ProgressSnapshot,
  RunHandle,
} from "../../shared/api/taxonomy_shared_api_vo";

/** FR-001: API reachability, controller state, active-run summary, offline banner. */
export interface StatusBarProps {
  health: HealthView;
  run: RunHandle | null;
  progress: ProgressSnapshot | null;
  baseUrl: string;
}

export function StatusBar({
  health,
  run,
  progress,
  baseUrl,
}: StatusBarProps) {
  const bannerRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (health.checked && !health.reachable) {
      bannerRef.current?.focus();
    }
  }, [health.checked, health.reachable]);
  const connection = !health.checked
    ? "CHECKING…"
    : health.reachable
      ? "CONNECTED"
      : "OFFLINE";
  return (
    <header className="statusbar">
      <div className="status-row">
        <span
          className={`badge ${health.reachable ? "ok" : "bad"}`}
          role="status"
        >
          API: {connection}
        </span>
        <span className="badge">Controller state: {health.state ?? "—"}</span>
        <span className="api-base">{baseUrl}</span>
      </div>
      <div className="status-row">
        {run ? (
          <span className="active-run" role="status">
            Run {run.run_id.slice(0, 8)} — {run.state}
            {progress ? ` · ${progress.percent}%` : ""}
          </span>
        ) : (
          <span className="active-run muted">
            No run tracked by this dashboard session.
          </span>
        )}
      </div>
      {health.checked && !health.reachable && (
        <div
          className="offline-banner"
          role="alert"
          tabIndex={-1}
          ref={bannerRef}
        >
          Local API unreachable at {baseUrl}. The dashboard cannot confirm
          any pipeline state; render controls are disabled until the API
          responds again.
        </div>
      )}
    </header>
  );
}
