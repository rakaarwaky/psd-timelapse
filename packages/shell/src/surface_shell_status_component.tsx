import { useEffect, useRef } from "react";

import type { DashboardController } from "../../shared/src/taxonomy_shared_api_vo";

/** FR-001: API reachability, controller state, active-run summary, offline banner. */
export function StatusBar({ ctrl }: { ctrl: DashboardController }) {
  const { health } = ctrl;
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
        <span className="api-base">{ctrl.baseUrl}</span>
      </div>
      <div className="status-row">
        {ctrl.run ? (
          <span className="active-run" role="status">
            Run {ctrl.run.run_id.slice(0, 8)} — {ctrl.run.state}
            {ctrl.progress ? ` · ${ctrl.progress.percent}%` : ""}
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
          Local API unreachable at {ctrl.baseUrl}. The dashboard cannot confirm
          any pipeline state; render controls are disabled until the API
          responds again.
        </div>
      )}
    </header>
  );
}
