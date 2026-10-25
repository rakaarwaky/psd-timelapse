import { useEffect, useRef } from "react";
import type { ApiErrorBody } from "../../shared/api/taxonomy_shared_api_vo";

/**
 * FR-006 / AC-006: the last structured error from any API call. The machine
 * code is primary; the message is shown beside it. Known codes also render a
 * short human label; unknown or empty codes render whatever raw string the API
 * sent — never a blank panel.
 */

/** Friendly labels for the API error codes this dashboard can receive. */
const ERROR_LABELS: Record<string, string> = {
  INPUT_MISSING: "Input file not found",
  INPUT_UNSUPPORTED: "Unsupported input type",
  ACTIVE_JOB_CONFLICT: "A render is already active",
  CONFIG_INVALID: "Invalid API configuration",
  CANCELED_BY_CALLER: "Canceled by the caller",
  OUTPUT_UNAVAILABLE: "Output not available",
};

export interface ErrorPanelProps {
  error: ApiErrorBody | null;
  onDismiss: () => void;
}

export function ErrorPanel({ error, onDismiss }: ErrorPanelProps) {
  const panelRef = useRef<HTMLDivElement | null>(null);
  // Move focus to the panel when a new error appears.
  const lastErrorRef = useRef<ApiErrorBody | null>(null);
  useEffect(() => {
    if (error !== null && lastErrorRef.current !== error) {
      panelRef.current?.focus();
    }
    lastErrorRef.current = error;
  }, [error]);

  return (
    <section className="panel errors" aria-label="Errors">
      <h2>Errors</h2>
      {error === null ? (
        <p className="hint">No errors reported.</p>
      ) : (
        <div className="error-box" role="alert" tabIndex={-1} ref={panelRef}>
          <p>
            <code data-testid="error-code">{error.code}</code>
            {ERROR_LABELS[error.code] ? (
              <span data-testid="error-label">
                {" "}
                ({ERROR_LABELS[error.code]})
              </span>
            ) : null}
            {error.stage !== "" ? ` (stage: ${error.stage})` : ""}
          </p>
          <p data-testid="error-message">
            {error.message !== ""
              ? error.message
              : "The API returned an error without a message."}
          </p>
          <button type="button" onClick={onDismiss}>
            Dismiss error
          </button>
        </div>
      )}
    </section>
  );
}
