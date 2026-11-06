import type {
  DashboardSnapshot,
  InputPath,
  OutputPath,
} from "./taxonomy_shared_api_vo";

/**
 * Outbound facade aggregate: implemented by the Agent orchestrator,
 * consumed by smart surfaces and the React state hook. State classification
 * uses the taxonomy terminal/idle sets so the contract owns the boundary.
 */
export interface IDashboardAggregate extends DashboardSnapshot {
  /** Computed: true when a non-terminal run is active. */
  readonly runActive: boolean;
  /** Computed: true when a valid inspection result is present. */
  readonly inspectValid: boolean;
  /** Computed: true when the user may start a render. */
  readonly canStart: boolean;
  /** Computed: human-readable reason `canStart` is false, or null. */
  readonly startBlockedReason: string | null;

  setInputPath(path: InputPath): void;
  setOutputPath(path: OutputPath): void;
  inspectPsd(): Promise<void>;
  start(): Promise<void>;
  cancel(): Promise<void>;
  retry(): Promise<void>;
  refreshOutput(): Promise<void>;
  dismissError(): void;
}
