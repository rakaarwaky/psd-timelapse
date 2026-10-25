import type {
  OutputMeta,
  RunHandle,
  RunResult,
} from "../../shared/api/taxonomy_shared_api_vo";
import { TERMINAL_STATES } from "../../shared/api/taxonomy_shared_state_constant";

function formatSize(bytes: number): string {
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

/**
 * FR-008 / AC-007: output evidence after a terminal run. The download link is
 * rendered only when GET /api/renders/{id}/output/meta reports available:true —
 * never fabricated for failed or cancelled runs.
 */
export interface OutputPanelProps {
  run: RunHandle | null;
  result: RunResult | null;
  meta: OutputMeta | null;
  baseUrl: string;
  onRefresh: () => void;
}

export function OutputPanel({
  run,
  result,
  meta,
  baseUrl,
  onRefresh,
}: OutputPanelProps) {
  const runTerminal =
    run !== null &&
    TERMINAL_STATES.includes(run.state.toLowerCase());
  const completed = run !== null && run.state.toLowerCase() === "completed";
  const sizeBytes = meta?.size_bytes ?? meta?.size ?? null;
  return (
    <section className="panel" aria-label="Output">
      <h2>Output</h2>
      {run === null ? (
        <p className="hint">No run yet.</p>
      ) : !runTerminal ? (
        <p className="hint">
          Output becomes available when the run completes.
        </p>
      ) : !completed ? (
        <p className="hint">
          No output for a {run.state} run — the dashboard does not fabricate
          download links.
        </p>
      ) : (
        <>
          {result?.video_path && (
            <p>
              Saved to <code>{result.video_path}</code>
            </p>
          )}
          {meta === null ? (
            <p role="status" className="hint">
              Checking output availability…
            </p>
          ) : meta.available ? (
            <>
              <p>
                {meta.path ?? result?.video_path ?? run.input_path}
                {sizeBytes !== null ? ` · ${formatSize(sizeBytes)}` : ""}
              </p>
              <a
                className="download-link"
                href={`${baseUrl}/api/renders/${encodeURIComponent(run.run_id)}/output`}
                download
              >
                Download MP4
              </a>
            </>
          ) : (
            <p role="status">
              Output not available yet on disk (output/meta reported available:
              false).
            </p>
          )}
          <div className="controls">
            <button type="button" onClick={onRefresh}>
              Refresh output info
            </button>
          </div>
        </>
      )}
    </section>
  );
}
