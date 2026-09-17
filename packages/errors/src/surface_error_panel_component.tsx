import type { DashboardController } from "@shared/taxonomy_shared_api_vo";

/**
 * FR-006 / AC-006: the last structured error from any API call. The machine
 * code is primary; the message is shown beside it. Unknown or empty codes
 * render whatever raw string the API sent — never a blank panel.
 */
export function ErrorPanel({ ctrl }: { ctrl: DashboardController }) {
  const { error } = ctrl;
  return (
    <section className="panel errors" aria-label="Errors">
      <h2>Errors</h2>
      {error === null ? (
        <p className="hint">No errors reported.</p>
      ) : (
        <div className="error-box" role="alert">
          <p>
            <code data-testid="error-code">{error.code}</code>
            {error.stage !== "" ? ` (stage: ${error.stage})` : ""}
          </p>
          <p data-testid="error-message">
            {error.message !== "" ? error.message : "The API returned an error without a message."}
          </p>
          <button type="button" onClick={ctrl.dismissError}>
            Dismiss error
          </button>
        </div>
      )}
    </section>
  );
}
