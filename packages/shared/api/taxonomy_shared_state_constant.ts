/** Terminal states per PRD glossary: COMPLETED / FAILED / CANCELLED. */
export const TERMINAL_STATES: readonly string[] = [
  "completed",
  "failed",
  "cancelled",
] as const;

/**
 * Pure predicate helpers extracted from the old taxonomy file so that the
 * Agent orchestrator can classify API state strings without importing any
 * executable code from the Taxonomy layer (§5).
 */
export function isTerminalState(state: string | null | undefined): boolean {
  return state != null && TERMINAL_STATES.includes(state.toLowerCase());
}

export function isIdleState(state: string | null | undefined): boolean {
  return state != null && state.toLowerCase() === "idle";
}
