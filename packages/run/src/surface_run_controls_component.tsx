import { useEffect, useRef, useState } from "react";

import type { RunHandle } from "../../shared/api/taxonomy_shared_api_vo";

/**
 * FR-004 / FR-007 / FR-009: start, cancel, retry.
 * Start is disabled unless the API reports idle/terminal state, inspection is
 * valid, and no request or run is in flight (single-flight, no double submit).
 *
 * Cancel is a two-step confirmation: the first click opens a dialog whose
 * default focus is the "Keep rendering" button (the safe choice). "Yes, cancel"
 * issues the actual cancel; "Keep rendering" dismisses the dialog with no call.
 */
export interface RunControlsProps {
  ctrl: {
    run: RunHandle | null;
    runActive: boolean;
    cancel(): void;
    canStart: boolean;
    busyAction: "cancel" | "retry" | null;
    starting: boolean;
    start(): void;
    retry(): void;
    startBlockedReason: string | null;
  };
}

export function RunControls({ ctrl }: RunControlsProps) {
  const runTerminal = ctrl.run !== null && !ctrl.runActive;
  const [confirmingCancel, setConfirmingCancel] = useState(false);
  const keepBtnRef = useRef<HTMLButtonElement | null>(null);
  const dialogRefRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (confirmingCancel) {
      keepBtnRef.current?.focus();
    }
  }, [confirmingCancel]);

  // If the run terminates while the dialog is open, close it without cancelling.
  useEffect(() => {
    if (!ctrl.runActive) {
      setConfirmingCancel(false);
    }
  }, [ctrl.runActive]);

  const openConfirm = (): void => setConfirmingCancel(true);
  const closeConfirm = (): void => setConfirmingCancel(false);
  const confirmCancel = (): void => {
    closeConfirm();
    void ctrl.cancel();
  };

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
            onClick={openConfirm}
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
      {ctrl.runActive && confirmingCancel && (
        <div
          className="confirm-dialog"
          role="alertdialog"
          aria-label="Confirm cancel render"
          aria-modal="true"
          ref={dialogRefRef}
        >
          <p>
            Cancel the active render? This stops the run; it cannot be resumed.
          </p>
          <div className="controls">
            <button type="button" onClick={confirmCancel}>
              Yes, cancel
            </button>
            <button type="button" ref={keepBtnRef} onClick={closeConfirm}>
              Keep rendering
            </button>
          </div>
        </div>
      )}
      {!ctrl.canStart && ctrl.startBlockedReason !== null && (
        <p className="hint" role="status">
          {ctrl.startBlockedReason}
        </p>
      )}
    </section>
  );
}
