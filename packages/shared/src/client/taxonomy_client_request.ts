/**
 * Request payloads for the PSD Timelapse client transport layer.
 *
 * Each interface mirrors the Pydantic request model accepted by the
 * corresponding FastAPI endpoint (`InspectRequest`, `StartRenderRequest`).
 */

// ── Inspect ──────────────────────────────────────────────
export interface InspectInputRequest {
  readonly input_path: string;
}

// ── Render ───────────────────────────────────────────────
export interface StartRenderRequest {
  readonly input_path: string;
  readonly output_path?: string | null;
}
