/**
 * Dashboard agent orchestrator.
 *
 * Coordinates the API capabilities into lifecycle flows, owns polling timers,
 * and maintains the dashboard state machine. Implements the DashboardController
 * aggregate (Contract) and DashboardOrchestratorLifecycle (Taxonomy structural).
 */

import type { DashboardApi } from "../../shared/api/contract_api_client_protocol";
import type { DashboardController } from "../../shared/api/contract_dashboard_aggregate";
import {
  isIdleState,
  isTerminalState,
} from "../../shared/api/taxonomy_shared_state_constant";
import type {
  ApiErrorBody,
  ApiErrorSignal,
  DashboardOrchestratorLifecycle,
  HealthResponse,
  HealthView,
  InspectView,
  OutputMeta,
  ProgressSnapshot,
  RunHandle,
  RunResult,
  SystemConfig,
} from "../../shared/api/taxonomy_shared_api_vo";

function bodyOf(signal: {
  code: string;
  message: string;
  stage: string;
}): ApiErrorBody {
  return { code: signal.code, message: signal.message, stage: signal.stage };
}

export class DashboardOrchestrator
  implements DashboardController, DashboardOrchestratorLifecycle
{
  private listeners = new Set<() => void>();
  private pollTimer: number | null = null;

  private _health: HealthView = {
    reachable: false,
    checked: false,
    state: null,
  };
  private _config: SystemConfig | null = null;
  private _inputPath = "";
  private _outputPath = "";
  private _inspect: InspectView = { result: null, error: null, pending: false };
  private _run: RunHandle | null = null;
  private _progress: ProgressSnapshot | null = null;
  private _progressWarning: string | null = null;
  private _result: RunResult | null = null;
  private _outputMeta: OutputMeta | null = null;
  private _starting = false;
  private _busyAction: "cancel" | "retry" | null = null;
  private _error: ApiErrorBody | null = null;
  private _inspectSeq = 0;

  constructor(
    private readonly api: DashboardApi,
    public readonly baseUrl: string,
    private readonly toErrorSignal: (
      err: unknown,
      fallbackStage?: string,
    ) => ApiErrorSignal,
    private readonly pollIntervalMs: number,
  ) {}

  // ── DashboardSnapshot property getters ────────────────────────────────────

  get health(): HealthView {
    return this._health;
  }
  get config(): SystemConfig | null {
    return this._config;
  }
  get inputPath(): string {
    return this._inputPath;
  }
  get outputPath(): string {
    return this._outputPath;
  }
  get inspect(): InspectView {
    return this._inspect;
  }
  get run(): RunHandle | null {
    return this._run;
  }
  get progress(): ProgressSnapshot | null {
    return this._progress;
  }
  get progressWarning(): string | null {
    return this._progressWarning;
  }
  get result(): RunResult | null {
    return this._result;
  }
  get outputMeta(): OutputMeta | null {
    return this._outputMeta;
  }
  get starting(): boolean {
    return this._starting;
  }
  get busyAction(): "cancel" | "retry" | null {
    return this._busyAction;
  }
  get error(): ApiErrorBody | null {
    return this._error;
  }
  get runActive(): boolean {
    return this._run !== null && !isTerminalState(this._run.state);
  }
  get inspectValid(): boolean {
    return (
      this._inspect.result !== null && this._inspect.result.valid !== false
    );
  }
  get canStart(): boolean {
    return (
      this._health.reachable &&
      this.inspectValid &&
      !this._starting &&
      !this.runActive &&
      !this._controllerBusy &&
      this._busyAction === null
    );
  }
  get startBlockedReason(): string | null {
    return !this._health.checked
      ? "Waiting for the local API…"
      : !this._health.reachable
        ? "The local API is unreachable."
        : !this.inspectValid
          ? "Inspect a valid PSD before starting."
          : this._starting ||
              this.runActive ||
              this._controllerBusy ||
              this._busyAction !== null
            ? "A render is already active."
            : null;
  }

  private get _controllerBusy(): boolean {
    return (
      this._health.checked &&
      this._health.reachable &&
      this._health.state !== null &&
      !isTerminalState(this._health.state) &&
      !isIdleState(this._health.state)
    );
  }

  // ── Lifecycle timer management (Agent autonomy per §9) ───────────────────

  startPolling(): void {
    if (this.pollTimer !== null) return;
    void this.loadConfig();
    void this.pollHealth();
    this.pollTimer = window.setInterval(() => {
      void this.pollHealth();
      if (this.runActive) void this.pollProgress();
    }, this.pollIntervalMs);
  }

  stopPolling(): void {
    if (this.pollTimer !== null) {
      window.clearInterval(this.pollTimer);
      this.pollTimer = null;
    }
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  private notify(): void {
    for (const listener of this.listeners) listener();
  }

  // ── Initial config fetch (mirrors the old useEffect) ─────────────────────

  loadConfig(): void {
    this.api
      .config()
      .then((c) => {
        this._config = c;
        this.notify();
      })
      .catch((err: unknown) => {
        this._error = bodyOf(this.toErrorSignal(err, "config"));
        this.notify();
      });
  }

  // ── Flow control actions ─────────────────────────────────────────────────

  setInputPath(path: string): void {
    this._inputPath = path;
    this._inspect = { result: null, error: null, pending: false };
    this._inspectSeq += 1;
    this.notify();
  }

  setOutputPath(path: string): void {
    this._outputPath = path;
    this.notify();
  }

  async inspectPsd(): Promise<void> {
    const path = this._inputPath.trim();
    if (path === "") return;
    const seq = this._inspectSeq;
    this._inspect = { result: null, error: null, pending: true };
    this.notify();
    try {
      const res = await this.api.inspect(path);
      if (this._inspectSeq !== seq) return;
      const invalidBody: ApiErrorBody = res.error
        ? {
            code: res.error.code ?? "INSPECTION_INVALID",
            message: res.error.message ?? "Input failed inspection.",
            stage: res.error.stage ?? "inspect",
          }
        : {
            code: "INSPECTION_INVALID",
            message: "Input failed inspection.",
            stage: "inspect",
          };
      this._inspect = {
        result: res,
        error: res.valid ? null : invalidBody,
        pending: false,
      };
      if (!res.valid) this._error = invalidBody;
    } catch (err) {
      if (this._inspectSeq !== seq) return;
      const signal = this.toErrorSignal(err, "inspect");
      this._inspect = {
        result: null,
        error: bodyOf(signal),
        pending: false,
      };
      this._error = bodyOf(signal);
    }
    this.notify();
  }

  async start(): Promise<void> {
    if (this._starting) return;
    const path = this._inputPath.trim();
    if (
      path === "" ||
      !this.inspectValid ||
      this.runActive ||
      this._controllerBusy ||
      this._busyAction !== null ||
      !this._health.reachable
    )
      return;
    this._starting = true;
    this.notify();
    try {
      const handle = await this.api.startRender(
        path,
        this._outputPath.trim() || undefined,
      );
      this._error = null;
      this._progress = null;
      this._progressWarning = null;
      this._result = null;
      this._outputMeta = null;
      this._run = handle;
      // Mirror the old progress-poll effect's immediate first tick.
      void this.pollProgress();
    } catch (err) {
      const signal = this.toErrorSignal(err, "start");
      this._error = bodyOf(signal);
      if (signal.status === 409 || signal.code === "ACTIVE_JOB_CONFLICT") {
        // AC-003: a conflict never creates a run — refresh health view.
        await this.pollHealth();
      }
    } finally {
      this._starting = false;
    }
    this.notify();
  }

  async cancel(): Promise<void> {
    const current = this._run;
    if (current === null || isTerminalState(current.state)) return;
    this._busyAction = "cancel";
    this.notify();
    try {
      await this.api.cancel(current.run_id);
      // Mirror the API's resulting state rather than assuming it.
      const h = await this.pollHealth();
      if (h !== null && isTerminalState(h.state)) {
        await this.adoptTerminalResult(current.run_id, h.state);
      }
    } catch (err) {
      this._error = bodyOf(this.toErrorSignal(err, "cancel"));
    } finally {
      this._busyAction = null;
    }
    this.notify();
  }

  async retry(): Promise<void> {
    const current = this._run;
    if (current === null || !isTerminalState(current.state)) return;
    this._busyAction = "retry";
    this.notify();
    try {
      const handle = await this.api.retry(current.run_id);
      // AC-010: adopt the NEW run; previous error/output evidence is dropped.
      this._error = null;
      this._progress = null;
      this._progressWarning = null;
      this._result = null;
      this._outputMeta = null;
      this._run = handle;
      // AC-010: new run — fetch its first progress snapshot immediately.
      void this.pollProgress();
    } catch (err) {
      this._error = bodyOf(this.toErrorSignal(err, "retry"));
    } finally {
      this._busyAction = null;
    }
    this.notify();
  }

  async refreshOutput(): Promise<void> {
    const current = this._run;
    if (current === null) return;
    try {
      this._outputMeta = await this.api.outputMeta(current.run_id);
    } catch (err) {
      this._error = bodyOf(this.toErrorSignal(err, "output"));
    }
    this.notify();
  }

  dismissError(): void {
    this._error = null;
    this.notify();
  }

  // ── Private polling and terminal adoption ────────────────────────────────

  private async pollHealth(): Promise<HealthResponse | null> {
    try {
      const h = await this.api.health();
      this._health = { reachable: true, checked: true, state: h.state };
      // Detect terminal state reached outside this dashboard (e.g. CLI start).
      const current = this._run;
      if (
        current !== null &&
        !isTerminalState(current.state) &&
        isTerminalState(h.state)
      ) {
        await this.adoptTerminalResult(current.run_id, h.state);
      }
      this.notify();
      return h;
    } catch {
      this._health = { reachable: false, checked: true, state: null };
      this.notify();
      return null;
    }
  }

  private async pollProgress(): Promise<void> {
    const runId = this._run?.run_id;
    if (runId === undefined) return;
    try {
      const snapshot = await this.api.progress(runId);
      this._progress = snapshot;
      this._progressWarning = null;
    } catch (err) {
      // FR-005: transient progress failures are a non-fatal warning; keep polling.
      this._progressWarning = this.toErrorSignal(err, "progress").message;
    }
    this.notify();
  }

  /** Fetch terminal evidence once the API reports a terminal controller state. */
  private async adoptTerminalResult(
    runId: string,
    stateHint: string,
  ): Promise<void> {
    try {
      const terminal: RunResult = await this.api.result(runId);
      this._result = terminal;
      this._run =
        this._run !== null && this._run.run_id === runId
          ? { ...this._run, state: terminal.state }
          : this._run;
      // FR-006: a terminal run's error is the last structured error.
      if (terminal.error) this._error = terminal.error;
      if (terminal.state.toLowerCase() === "completed") {
        try {
          this._outputMeta = await this.api.outputMeta(runId);
        } catch (err) {
          this._error = bodyOf(this.toErrorSignal(err, "output"));
        }
      }
    } catch (err) {
      // Result endpoint unavailable: still mirror the state reported by health.
      this._run =
        this._run !== null && this._run.run_id === runId
          ? { ...this._run, state: stateHint }
          : this._run;
      const signal = this.toErrorSignal(err, "result");
      if (signal.status === 404) return;
      this._error = bodyOf(signal);
    }
    this.notify();
  }
}
