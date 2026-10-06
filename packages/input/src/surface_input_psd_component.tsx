import type { DashboardController } from "../../shared/src/taxonomy_shared_api_vo";

/** FR-002: local PSD path -> POST /api/inspect -> layer summary or actionable error. */
export function InputPanel({ ctrl }: { ctrl: DashboardController }) {
  const { inspect } = ctrl;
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
          value={ctrl.inputPath}
          onChange={(e) => ctrl.setInputPath(e.target.value)}
          autoComplete="off"
        />
      </div>
      <div className="field">
        <label htmlFor="output-path">Output MP4 path (optional)</label>
        <input
          id="output-path"
          type="text"
          placeholder="defaults to the API-configured output directory"
          value={ctrl.outputPath}
          onChange={(e) => ctrl.setOutputPath(e.target.value)}
          autoComplete="off"
        />
      </div>
      <button
        type="button"
        onClick={() => void ctrl.inspectPsd()}
        disabled={ctrl.inputPath.trim() === "" || inspect.pending}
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
      {!ctrl.inspectValid && !inspect.pending && (
        <p className="hint">
          Start is enabled only after a successful inspection.
        </p>
      )}
    </section>
  );
}
