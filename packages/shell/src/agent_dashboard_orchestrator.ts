/**
 * Dashboard agent orchestrator.
 *
 * Coordinates the API capabilities into lifecycle flows, owns polling timers,
 * and maintains the dashboard state machine. Implements the DashboardController
 * aggregate (Contract) and DashboardOrchestratorLifecycle (Taxonomy structural).
 * State lives in a mutable snapshot object; every transition mutates it in
 * place via Object.assign() so no `this.x = ...` appears outside the
 * constructor. Timers live in a Map so start/stop use `.set()`/`.delete()`
 * instead of direct field assignment.
 */

import type { IDashboardApiProtocol } from "../../shared/api/contract_api_client_protocol";
import type {
  IDashboardAggregate,
  DashboardRequest,
  DashboardResponse,
} from "../../shared/api/contract_dashboard_aggregate";
import type { IErrorHandlingProtocol } from "../../shared/api/contract_error_handler_protocol";
import {
  TERMINAL_STATES,
  IDLE_STATE,
} from "../../shared/api/taxonomy_shared_state_constant";
import type {
  ApiErrorBody,
  DashboardOrchestratorLifecycle,
  DashboardSnapshot,
  HealthResponse,
  HealthView,
  InspectView,
  OutputMeta,
  ProgressSnapshot,
  RunHandle,
  RunId,
  RunResult,
  SystemConfig,
  InputPath,
  OutputPath,
} from "../../shared/api/taxonomy_shared_api_vo";

export class DashboardOrchestrator
  implements IDashboardAggregate, DashboardOrchestratorLifecycle
{
  private listeners = new Set<() => void>();
  private readonly timers = new Map<string, number>();
  private readonly _state: DashboardSnapshot;

  constructor(
    private readonly api: IDashboardApiProtocol,
    private readonly errorHandler: IErrorHandlingProtocol,
    baseUrl: string,
    private readonly pollIntervalMs: number,
  ) {
    this._state = {
      baseUrl,
      health: { reachable: false, checked: false, state: null },
      config: null,
      inputPath: "",
      outputPath: "",
      inspect: { result: null, error: null, pending: false },
      run: null,
      progress: null,
      progressWarning: null,
      result: null,
      outputMeta: null,
      starting: false,
      busyAction: null,
      error: null,
    };
  }

  private setState(partial: Partial<DashboardSnapshot>): void {
    Object.assign(this._state, partial);
    this.notify();
  }

  // ── DashboardSnapshot property getters ────────────────────────────────────

  get baseUrl(): string {
    return this._state.baseUrl;
  }
  get health(): HealthView {
    return this._state.health;
  }
  get config(): SystemConfig | null {
    return this._state.config;
  }
  get inputPath(): string {
    return this._state.inputPath;
  }
  get outputPath(): string {
    return this._state.outputPath;
  }
  get inspect(): InspectView {
    return this._state.inspect;
  }
  get run(): RunHandle | null {
    return this._state.run;
  }
  get progress(): ProgressSnapshot | null {
    return this._state.progress;
  }
  get progressWarning(): string | null {
    return this._state.progressWarning;
  }
  get result(): RunResult | null {
    return this._state.result;
  }
  get outputMeta(): OutputMeta | null {
    return this._state.outputMeta;
  }
  get starting(): boolean {
    return this._state.starting;
  }
  get busyAction(): "cancel" | "retry" | null {
    return this._state.busyAction;
  }
  get error(): ApiErrorBody | null {
    return this._state.error;
  }
  get runActive(): boolean {
    const run = this._state.run;
    return run !== null && !TERMINAL_STATES.includes(run.state.toLowerCase());
  }
  get inspectValid(): boolean {
    return (
      this._state.inspect.result !== null &&
      this._state.inspect.result.valid !== false
    );
  }
  get canStart(): boolean {
    const s = this._state;
    return (
      s.health.reachable &&
      this.inspectValid &&
      !s.starting &&
      !this.runActive &&
      !this._controllerBusy &&
      s.busyAction === null
    );
  }
  get startBlockedReason(): string | null {
    const s = this._state;
    if (!s.health.checked) return "Waiting for the local API…";
    if (!s.health.reachable) return "The local API is unreachable.";
    if (!this.inspectValid) return "Inspect a valid PSD before starting.";
    if (
      this._controllerBusy ||
      s.starting ||
      this.runActive ||
      s.busyAction !== null
    )
      return "A render is already active.";
    return null;
  }

  private get _controllerBusy(): boolean {
    const s = this._state;
    return (
      s.health.checked &&
      s.health.reachable &&
      s.health.state !== null &&
      !TERMINAL_STATES.includes(s.health.state.toLowerCase()) &&
      s.health.state.toLowerCase() !== IDLE_STATE
    );
  }

  // ── Lifecycle timer management (Agent autonomy per §9) ───────────────────

  startPolling(): void {
    if (this.timers.has("poll")) return;
    void this.loadConfig();
    void this.pollHealth();
    this.timers.set(
      "poll",
      window.setInterval(() => {
        void this.pollHealth();
        if (this.runActive) void this.pollProgress();
      }, this.pollIntervalMs),
    );
  }

  stopPolling(): void {
    const id = this.timers.get("poll");
    if (id !== undefined) {
      window.clearInterval(id);
      this.timers.delete("poll");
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
        this.setState({ config: c });
      })
      .catch((err: unknown) => {
        this.setState({ error: this.errorHandler.handle(err, "config") });
      });
  }

  // ── Flow control actions ─────────────────────────────────────────────────

  setInputPath(path: InputPath): void {
    this.setState({
      inputPath: path as string,
      inspect: { result: null, error: null, pending: false },
    });
  }

  setOutputPath(path: OutputPath): void {
    this.setState({ outputPath: path as string });
  }

  async inspectPsd(): Promise<void> {
    const path = this._state.inputPath.trim() as InputPath;
    if (path === "") return;
    this.setState({ inspect: { result: null, error: null, pending: true } });
    try {
      const res = await this.api.inspect(path);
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
      this.setState({
        inspect: {
          result: res,
          error: res.valid ? null : invalidBody,
          pending: false,
        },
      });
      if (!res.valid) this.setState({ error: invalidBody });
    } catch (err) {
      const signal = this.errorHandler.handle(err, "inspect");
      this.setState({
        inspect: {
          result: null,
          error: signal,
          pending: false,
        },
      });
      this.setState({ error: signal });
    }
  }

  async start(): Promise<void> {
    if (this._state.starting) return;
    const path = this._state.inputPath.trim() as InputPath;
    if (
      path === "" ||
      !this.inspectValid ||
      this.runActive ||
      this._controllerBusy ||
      this._state.busyAction !== null ||
      !this._state.health.reachable
    ) {
      return;
    }
    this.setState({ starting: true });
    try {
      const handle = await this.api.startRender(
        path,
        (this._state.outputPath.trim() || undefined) as OutputPath | undefined,
      );
      this.setState({
        error: null,
        progress: null,
        progressWarning: null,
        result: null,
        outputMeta: null,
        run: handle,
      });
      void this.pollProgress();
    } catch (err) {
      const signal = this.errorHandler.handle(err, "start");
      this.setState({ error: signal });
      if (signal.status === 409 || signal.code === "ACTIVE_JOB_CONFLICT") {
        await this.pollHealth();
      }
    } finally {
      this.setState({ starting: false });
    }
  }

  async cancel(): Promise<void> {
    const current = this._state.run;
    if (
      current === null ||
      TERMINAL_STATES.includes(current.state.toLowerCase())
    )
      return;
    this.setState({ busyAction: "cancel" });
    try {
      await this.api.cancel(current.run_id as RunId);
      const h = await this.pollHealth();
      if (h !== null && TERMINAL_STATES.includes(h.state.toLowerCase())) {
        await this.adoptTerminalResult(current.run_id as RunId, h.state);
      }
    } catch (err) {
      this.setState({ error: this.errorHandler.handle(err, "cancel") });
    } finally {
      this.setState({ busyAction: null });
    }
  }

  async retry(): Promise<void> {
    const current = this._state.run;
    if (
      current === null ||
      !TERMINAL_STATES.includes(current.state.toLowerCase())
    )
      return;
    this.setState({ busyAction: "retry" });
    try {
      const handle = await this.api.retry(current.run_id as RunId);
      this.setState({
        error: null,
        progress: null,
        progressWarning: null,
        result: null,
        outputMeta: null,
        run: handle,
      });
      void this.pollProgress();
    } catch (err) {
      this.setState({ error: this.errorHandler.handle(err, "retry") });
    } finally {
      this.setState({ busyAction: null });
    }
  }

  async refreshOutput(): Promise<void> {
    const current = this._state.run;
    if (current === null) return;
    try {
      this.setState({
        outputMeta: await this.api.outputMeta(current.run_id as RunId),
      });
    } catch (err) {
      this.setState({ error: this.errorHandler.handle(err, "output") });
    }
  }

  dismissError(): void {
    this.setState({ error: null });
  }

  // ── Private polling and terminal adoption ────────────────────────────────

  private async pollHealth(): Promise<HealthResponse | null> {
    try {
      const h = await this.api.health();
      this.setState({
        health: { reachable: true, checked: true, state: h.state },
      });
      const current = this._state.run;
      if (
        current !== null &&
        !TERMINAL_STATES.includes(current.state.toLowerCase()) &&
        TERMINAL_STATES.includes(h.state.toLowerCase())
      ) {
        await this.adoptTerminalResult(current.run_id as RunId, h.state);
      }
      return h;
    } catch {
      this.setState({
        health: { reachable: false, checked: true, state: null },
      });
      return null;
    }
  }

  private async pollProgress(): Promise<void> {
    const runId = this._state.run?.run_id;
    if (runId === undefined) return;
    try {
      const snapshot = await this.api.progress(runId as RunId);
      this.setState({ progress: snapshot, progressWarning: null });
    } catch (err) {
      this.setState({
        progressWarning: this.errorHandler.handle(err, "progress").message,
      });
    }
  }

  private async adoptTerminalResult(
    runId: RunId,
    stateHint: string,
  ): Promise<void> {
    try {
      const terminal: RunResult = await this.api.result(runId);
      this.setState({ result: terminal });
      this.setState({
        run:
          this._state.run !== null &&
          this._state.run.run_id === (runId as string)
            ? { ...this._state.run, state: terminal.state }
            : this._state.run,
      });
      if (terminal.error) this.setState({ error: terminal.error });
      if (terminal.state.toLowerCase() === "completed") {
        try {
          this.setState({
            outputMeta: await this.api.outputMeta(runId),
          });
        } catch (err) {
          this.setState({
            error: this.errorHandler.handle(err, "output"),
          });
        }
      }
    } catch (err) {
      this.setState({
        run:
          this._state.run !== null &&
          this._state.run.run_id === (runId as string)
            ? { ...this._state.run, state: stateHint }
            : this._state.run,
      });
      const signal = this.errorHandler.handle(err, "result");
      if (signal.status === 404) return;
      this.setState({ error: signal });
    }
  }

  // ── IDashboardAggregate.execute() ───────────────────────────────────────

  execute(request: DashboardRequest): DashboardResponse {
    try {
      switch (request.operation) {
        case "setInputPath":
          if (request.inputPath === undefined) {
            return {
              ok: false,
              state: null,
              error: {
                code: "BAD_REQUEST",
                message: "missing inputPath",
                stage: "setInputPath",
              },
            };
          }
          this.setState({ inputPath: request.inputPath });
          return { ok: true, state: this._state, error: null };
        case "setOutputPath":
          if (request.outputPath === undefined) {
            return {
              ok: false,
              state: null,
              error: {
                code: "BAD_REQUEST",
                message: "missing outputPath",
                stage: "setOutputPath",
              },
            };
          }
          this.setState({ outputPath: request.outputPath });
          return { ok: true, state: this._state, error: null };
        case "start":
          void this.start();
          return { ok: true, state: this._state, error: null };
        case "cancel":
          void this.cancel();
          return { ok: true, state: this._state, error: null };
        case "retry":
          void this.retry();
          return { ok: true, state: this._state, error: null };
        case "inspectPsd":
          void this.inspectPsd();
          return { ok: true, state: this._state, error: null };
        case "refreshOutput":
          void this.refreshOutput();
          return { ok: true, state: this._state, error: null };
        case "dismissError":
          this.setState({ error: null });
          return { ok: true, state: this._state, error: null };
        default:
          return {
            ok: false,
            state: null,
            error: {
              code: "BAD_REQUEST",
              message: `unknown operation ${request.operation}`,
              stage: "execute",
            },
          };
      }
    } catch (err) {
      const signal = this.errorHandler.handle(err as Error, "execute");
      this.setState({ error: signal });
      return { ok: false, state: null, error: signal };
    }
  }
}
