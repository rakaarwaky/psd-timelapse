import type { DashboardSnapshot } from "../../shared/api/taxonomy_shared_api_vo";

/** FR-002: local PSD path -> POST /api/inspect -> layer summary or actionable error. */
export interface InputPanelProps {
  snapshot: DashboardSnapshot;
  onInspect: () => void;
  onSetInput: (p: string) => void;
  onSetOutput: (p: string) => void;
}

/** Derived from the stored inspect view; mirrors the orchestrator's getter. */
function inspectValid(snapshot: DashboardSnapshot): boolean {
  const r = snapshot.inspect.result;
  return r !== null && r.valid !== false;
}

export function InputPanel({
  snapshot,
  onInspect,
  onSetInput,
  onSetOutput,
}: InputPanelProps) {
  const { inspect, inputPath, outputPath } = snapshot;
  const valid = inspectValid(snapshot);
  const result = inspect.result;
  const count = result?.layer_count ?? 0;
  return (
    <section className="panel" aria-label="Input">
      <h2>Input</h2>
      <div className="field">
        <label htmlFor="psd-path">Local PSD path</label>
        <input
          id="psd-path"
          type="text"
          placeholder="/data/input/artwork.psd"
          value={inputPath}
          onChange={(e) => onSetInput(e.target.value)}
          autoComplete="off"
        />
      </div>
      <div className="field">
        <label htmlFor="output-path">Output MP4 path (optional)</label>
        <input
          id="output-path"
          type="text"
          placeholder="defaults to the API-configured output directory"
          value={outputPath}
          onChange={(e) => onSetOutput(e.target.value)}
          autoComplete="off"
        />
      </div>
      <button
        type="button"
        onClick={onInspect}
        disabled={inputPath.trim() === "" || inspect.pending}
      >
        Inspect PSD
      </button>
      {inspect.pending && (
        <p role="status" className="hint">
          Inspecting…
        </p>
      )}
      {result !== null && result.valid && (
        <div className="inspect-summary">
          <p data-testid="inspect-summary">
            {count} {count === 1 ? "layer" : "layers"} · {result.input_path}
          </p>
          {result.layers.length > 0 && (
            <ul aria-label="Layer summary">
              {result.layers.map((layer, i) => (
                <li key={`${layer.name}-${i}`}>
                  {layer.name}
                  {layer.type ? ` · ${layer.type}` : ""}
                  {layer.visible === undefined
                    ? ""
                    : layer.visible
                      ? " · visible"
                      : " · hidden"}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {inspect.error !== null && (
        <p className="error-box" role="alert">
          <code>{inspect.error.code}</code> — {inspect.error.message}
          {inspect.error.stage ? ` (stage: ${inspect.error.stage})` : ""}
        </p>
      )}
      {!valid && !inspect.pending && (
        <p className="hint">
          Start is enabled only after a successful inspection.
        </p>
      )}
    </section>
  );
}
