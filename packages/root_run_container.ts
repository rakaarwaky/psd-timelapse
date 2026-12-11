/**
 * Side-effect-free web helpers for localStorage-backed run persistence.
 *
 * The composition root (`root_web_main_entry.ts`) imports these so the
 * persist/load contract is tested against the real implementation rather
 * than a hand-copied re-implementation in the test suite.
 *
 * Keys and format:
 *   - `pt-active-run` — `{ runId, inputPath }` (falls back to legacy
 *     plain-string runId on parse failure).
 *   - `pt-completed-runs` — array of completed-run records.
 *   - `pt-queued-runs` — array of queued-run records awaiting a render slot.
 */

export const RUN_KEY = "pt-active-run";
export const COMPLETED_KEY = "pt-completed-runs";
export const QUEUED_KEY = "pt-queued-runs";

export interface ActiveRunRecord {
  readonly runId: string;
  readonly inputPath: string;
}

export interface CompletedRunRecord {
  readonly id: string;
  readonly outputPath?: string | null;
  readonly sizeBytes?: number | null;
  readonly durationSeconds?: number | null;
}

export interface QueuedRunRecord {
  readonly id: string;
  readonly inputPath: string;
  readonly sizeBytes?: number | null;
}

function isBrowserStorageAvailable(): boolean {
  try {
    return typeof window !== "undefined" && !!window.localStorage;
  } catch {
    return false;
  }
}

/** Load the persisted active run record, or null when none/unreadable. */
export function loadActiveRun(): ActiveRunRecord | null {
  try {
    if (!isBrowserStorageAvailable()) return null;
    const raw = window.localStorage.getItem(RUN_KEY);
    if (!raw) return null;
    try {
      const parsed = JSON.parse(raw) as Partial<ActiveRunRecord> | string;
      if (typeof parsed === "string") {
        // Legacy plain-string value (backward compat).
        return { runId: parsed, inputPath: "" };
      }
      if (parsed && typeof parsed.runId === "string") {
        return { runId: parsed.runId, inputPath: parsed.inputPath ?? "" };
      }
      return { runId: raw, inputPath: "" };
    } catch {
      return { runId: raw, inputPath: "" };
    }
  } catch {
    return null;
  }
}

/** Persist the active run (runId + inputPath). Surfaces failures via console.warn. */
export function persistActiveRun(runId: string, inputPath: string): void {
  try {
    if (!isBrowserStorageAvailable()) return;
    window.localStorage.setItem(RUN_KEY, JSON.stringify({ runId, inputPath }));
  } catch (err) {
    console.warn("persistActiveRun: failed to persist active run", err);
  }
}

/** Clear the persisted active run. Surfaces failures via console.warn. */
export function clearActiveRun(): void {
  try {
    if (!isBrowserStorageAvailable()) return;
    window.localStorage.removeItem(RUN_KEY);
  } catch (err) {
    console.warn("clearActiveRun: failed to clear active run", err);
  }
}

/** Load the completed-runs list (empty array when absent/unreadable). */
export function loadCompletedRuns(): ReadonlyArray<CompletedRunRecord> {
  try {
    if (!isBrowserStorageAvailable()) return [];
    const raw = window.localStorage.getItem(COMPLETED_KEY);
    return raw ? (JSON.parse(raw) as ReadonlyArray<CompletedRunRecord>) : [];
  } catch {
    return [];
  }
}

/** Load the queued-runs list (empty array when absent/unreadable). */
export function loadQueuedRuns(): ReadonlyArray<QueuedRunRecord> {
  try {
    if (!isBrowserStorageAvailable()) return [];
    const raw = window.localStorage.getItem(QUEUED_KEY);
    return raw ? (JSON.parse(raw) as ReadonlyArray<QueuedRunRecord>) : [];
  } catch {
    return [];
  }
}

/** Persist the queued-runs list. Surfaces failures via console.warn. */
export function persistQueuedRuns(
  records: ReadonlyArray<QueuedRunRecord>,
): void {
  try {
    if (!isBrowserStorageAvailable()) return;
    window.localStorage.setItem(QUEUED_KEY, JSON.stringify(records));
  } catch (err) {
    console.warn("persistQueuedRuns: failed to persist queued runs", err);
  }
}

/** Clear the queued-runs list. Surfaces failures via console.warn. */
export function clearQueuedRuns(): void {
  try {
    if (!isBrowserStorageAvailable()) return;
    window.localStorage.removeItem(QUEUED_KEY);
  } catch (err) {
    console.warn("clearQueuedRuns: failed to clear queued runs", err);
  }
}
