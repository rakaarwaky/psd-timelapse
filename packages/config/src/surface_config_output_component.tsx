import type { SystemConfig } from "../../shared/api/taxonomy_shared_api_vo";

/** FR-003: read-only view of GET /api/config defaults. Editing is out of scope for P2. */
export interface ConfigPanelProps {
  config: SystemConfig | null;
}

export function ConfigPanel({ config }: ConfigPanelProps) {
  return (
    <section className="panel" aria-label="Configuration">
      <h2>Configuration (read-only)</h2>
      {config === null ? (
        <p role="status" className="hint">
          Loading configuration from the API…
        </p>
      ) : (
        <dl className="config-grid">
          <dt>Resolution</dt>
          <dd>
            {config.width}×{config.height}
          </dd>
          <dt>FPS</dt>
          <dd>{config.fps}</dd>
          <dt>Codec</dt>
          <dd>{config.codec}</dd>
          <dt>CRF</dt>
          <dd>{config.crf}</dd>
          <dt>Preset</dt>
          <dd>{config.preset}</dd>
          <dt>Pixel format</dt>
          <dd>{config.pixel_format}</dd>
          <dt>Output directory</dt>
          <dd>{config.output_dir}</dd>
          <dt>Cleanup on failure</dt>
          <dd>{config.cleanup_on_failure ? "yes" : "no"}</dd>
        </dl>
      )}
    </section>
  );
}
