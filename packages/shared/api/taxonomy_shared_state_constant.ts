/** Terminal states per PRD glossary: COMPLETED / FAILED / CANCELLED. */
export const TERMINAL_STATES: readonly string[] = [
  "completed",
  "failed",
  "cancelled",
] as const;

/** Idle state per PRD glossary: the API is idle before a render starts. */
export const IDLE_STATE: string = "idle";

/** Mandatory state classification used across the dashboard feature. */
export enum DashboardState {
  Idle = "idle",
  Completed = "completed",
  Failed = "failed",
  Cancelled = "cancelled",
}
