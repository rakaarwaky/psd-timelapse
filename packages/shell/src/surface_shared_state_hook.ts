/**
 * Dashboard state controller.
 *
 * Single source of truth for the UI. Every value mirrors the Python API:
 * health is polled continuously, progress is polled (1s) only while the run
 * is non-terminal, and terminal evidence + output availability are fetched
 * once the API reports a terminal state. The hook keeps no pipeline model of
 * its own: states are opaque strings, and the only classification is the
 * shared terminal-state set from taxonomy_shared_api_vo.ts.
 *
 * Accepts all external dependencies via DashboardDeps (DI) so the hook stays
 * pure of controller imports — only taxonomy types cross the layer boundary.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import type {
  ApiErrorBody,
  DashboardController,
  DashboardDeps,
  HealthResponse,
  HealthView,
  InspectView,
  OutputMeta,
  ProgressSnapshot,
  RunHandle,
  RunResult,
  SystemConfig,
} from "../../shared/src/taxonomy_shared_api_vo";
import {
  isIdleState,
  isTerminalState,
} from "../../shared/src/taxonomy_shared_api_vo";

export const POLL_INTERVAL_MS = 1000;

function bodyOf(signal: {
  code: string;
  message: string;
  stage: string;
}): ApiErrorBody {
  return { code: signal.code, message: signal.message, stage: signal.stage };
}

export function useDashboard({
  api,
  baseUrl,
  toErrorSignal,
}: DashboardDeps): DashboardController {
  const [health, setHealth] = useState<HealthView>({
    reachable: false,
    checked: false,
    state: null,
  });
  const [config, setConfig] = useState<SystemConfig | null>(null);
  const [inputPath, setInputPathState] = useState("");
  const [outputPath, setOutputPath] = useState("");
  const [inspect, setInspect] = useState<InspectView>({
    result: null,
    error: null,
    pending: false,
  });
  const [run, setRun] = useState<RunHandle | null>(null);
  const [progress, setProgress] = useState<ProgressSnapshot | null>(null);
  const [progressWarning, setProgressWarning] = useState<string | null>(null);
  const [result, setResult] = useState<RunResult | null>(null);
  const [outputMeta, setOutputMeta] = useState<OutputMeta | null>(null);
  const [starting, setStarting] = useState(false);
  const [busyAction, setBusyAction] = useState<"cancel" | "retry" | null>(null);
  const [error, setError] = useState<ApiErrorBody | null>(null);

  const runRef = useRef<RunHandle | null>(null);
  runRef.current = run;
  const startingRef = useRef(false);
  // Bumped whenever the input changes so an in-flight inspection whose path is
  // no longer current cannot re-enable Start with a stale result.
  const inspectSeqRef = useRef(0);

  const runActive = run !== null && !isTerminalState(run.state);
  const controllerBusy =
    health.checked &&
    health.reachable &&
    health.state !== null &&
    !isTerminalState(health.state) &&
    !isIdleState(health.state);
  const inspectValid =
    inspect.result !== null && inspect.result.valid !== false;

  /** Fetch terminal evidence once the API reports a terminal controller state. */
  const adoptTerminalResult = useCallback(
    async (runId: string, stateHint: string): Promise<void> => {
      try {
        const terminal: RunResult = await api.result(runId);
        setResult(terminal);
        setRun((prev: RunHandle | null) =>
          prev && prev.run_id === runId
            ? { ...prev, state: terminal.state }
            : prev,
        );
        // FR-006: a terminal run's error is the last structured error.
        if (terminal.error) setError(terminal.error);
        if (terminal.state.toLowerCase() === "completed") {
          try {
            setOutputMeta(await api.outputMeta(runId));
          } catch (err) {
            setError(bodyOf(toErrorSignal(err, "output")));
          }
        }
      } catch (err) {
        // Result endpoint unavailable: still mirror the state reported by health.
        setRun((prev: RunHandle | null) =>
          prev && prev.run_id === runId ? { ...prev, state: stateHint } : prev,
        );
        const signal = toErrorSignal(err, "result");
        if (signal.status === 404) return;
        setError(bodyOf(signal));
      }
    },
    [api, toErrorSignal],
  );

  // Health probe: immediate + every second. Drives offline state, the state
  // badge, and terminal-run detection (state refresh for the 409 path reuses it).
  const probeHealth = useCallback(async (): Promise<HealthResponse | null> => {
    try {
      const h = await api.health();
      setHealth({ reachable: true, checked: true, state: h.state });
      return h;
    } catch {
      setHealth({ reachable: false, checked: true, state: null });
      return null;
    }
  }, [api]);

  useEffect(() => {
    let alive = true;
    let busy = false;
    const tick = async (): Promise<void> => {
      if (busy || !alive) return;
      busy = true;
      const h = await probeHealth();
      busy = false;
      if (!alive || !h) return;
      const current = runRef.current;
      if (
        current &&
        !isTerminalState(current.state) &&
        isTerminalState(h.state)
      ) {
        await adoptTerminalResult(current.run_id, h.state);
      }
    };
    void tick();
    const id = window.setInterval(() => void tick(), POLL_INTERVAL_MS);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [probeHealth, adoptTerminalResult]);

  // Config defaults are read once; the panel is display-only.
  useEffect(() => {
    let alive = true;
    api
      .config()
      .then((c: SystemConfig) => {
        if (alive) setConfig(c);
      })
      .catch((err: unknown) => {
        if (alive) setError(bodyOf(toErrorSignal(err, "config")));
      });
    return () => {
      alive = false;
    };
  }, [api, toErrorSignal]);

  // Progress poll: only while the run is active; stops on terminal state.
  const runId = run?.run_id ?? null;
  useEffect(() => {
    if (runId === null || !runActive) return;
    let alive = true;
    let busy = false;
    const tick = async (): Promise<void> => {
      if (busy || !alive) return;
      busy = true;
      try {
        const snapshot = await api.progress(runId);
        if (alive) {
          setProgress(snapshot);
          setProgressWarning(null);
        }
      } catch (err) {
        // FR-005: transient progress failures are a non-fatal warning; keep polling.
        if (alive)
          setProgressWarning(bodyOf(toErrorSignal(err, "progress")).message);
      } finally {
        busy = false;
      }
    };
    void tick();
    const id = window.setInterval(() => void tick(), POLL_INTERVAL_MS);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [runId, runActive, api, toErrorSignal]);

  // Editing the input invalidates any previous inspection (FR-002: never start
  // from an invalid or uninspected input).
  const setInputPath = useCallback((path: string): void => {
    setInputPathState(path);
    setInspect({ result: null, error: null, pending: false });
    // Bump sequence so in-flight inspection with old path cannot win.
    inspectSeqRef.current += 1;
  }, []);

  const inspectPsd = useCallback(async (): Promise<void> => {
    const path = inputPath.trim();
    if (path === "") return;
    const seq = inspectSeqRef.current;
    setInspect({ result: null, error: null, pending: true });
    try {
      const res = await api.inspect(path);
      if (inspectSeqRef.current !== seq) return;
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
      setInspect({
        result: res,
        error: res.valid ? null : invalidBody,
        pending: false,
      });
      if (!res.valid) setError(invalidBody);
    } catch (err) {
      if (inspectSeqRef.current !== seq) return;
      const signal = toErrorSignal(err, "inspect");
      setInspect({ result: null, error: bodyOf(signal), pending: false });
      setError(bodyOf(signal));
    }
  }, [inputPath, api, toErrorSignal]);

  const start = useCallback(async (): Promise<void> => {
    // Single flight: no second POST while one is in flight or a run is active.
    if (startingRef.current) return;
    const path = inputPath.trim();
    if (
      path === "" ||
      !inspectValid ||
      runActive ||
      controllerBusy ||
      busyAction !== null ||
      !health.reachable
    )
      return;
    startingRef.current = true;
    setStarting(true);
    try {
      const handle = await api.startRender(
        path,
        outputPath.trim() || undefined,
      );
      setError(null);
      setProgress(null);
      setProgressWarning(null);
      setResult(null);
      setOutputMeta(null);
      setRun(handle);
    } catch (err) {
      const signal = toErrorSignal(err, "start");
      setError(bodyOf(signal));
      if (signal.status === 409 || signal.code === "ACTIVE_JOB_CONFLICT") {
        // AC-003: a conflict never creates a run — the dashboard surfaces the
        // code/message above and refreshes its view of controller state here.
        await probeHealth();
      }
    } finally {
      startingRef.current = false;
      setStarting(false);
    }
  }, [
    inputPath,
    outputPath,
    inspectValid,
    runActive,
    controllerBusy,
    health.reachable,
    probeHealth,
    api,
    toErrorSignal,
  ]);

  const cancel = useCallback(async (): Promise<void> => {
    const current = runRef.current;
    if (current === null || isTerminalState(current.state)) return;
    setBusyAction("cancel");
    try {
      await api.cancel(current.run_id);
      // Mirror the API's resulting state rather than assuming it.
      const h = await probeHealth();
      if (h && isTerminalState(h.state)) {
        await adoptTerminalResult(current.run_id, h.state);
      }
    } catch (err) {
      setError(bodyOf(toErrorSignal(err, "cancel")));
    } finally {
      setBusyAction(null);
    }
  }, [adoptTerminalResult, probeHealth, api, toErrorSignal]);

  const retry = useCallback(async (): Promise<void> => {
    const current = runRef.current;
    if (current === null || !isTerminalState(current.state)) return;
    setBusyAction("retry");
    try {
      const handle = await api.retry(current.run_id);
      // AC-010: adopt the NEW run; previous error/output evidence is dropped.
      setError(null);
      setProgress(null);
      setProgressWarning(null);
      setResult(null);
      setOutputMeta(null);
      setRun(handle);
    } catch (err) {
      setError(bodyOf(toErrorSignal(err, "retry")));
    } finally {
      setBusyAction(null);
    }
  }, [api, toErrorSignal]);

  const refreshOutput = useCallback(async (): Promise<void> => {
    const current = runRef.current;
    if (current === null) return;
    try {
      setOutputMeta(await api.outputMeta(current.run_id));
    } catch (err) {
      setError(bodyOf(toErrorSignal(err, "output")));
    }
  }, [api, toErrorSignal]);

  const dismissError = useCallback((): void => setError(null), []);

  const startBlockedReason = !health.checked
    ? "Waiting for the local API…"
    : !health.reachable
      ? "The local API is unreachable."
      : !inspectValid
        ? "Inspect a valid PSD before starting."
        : starting || runActive || controllerBusy || busyAction !== null
          ? "A render is already active."
          : null;

  return {
    baseUrl,
    health,
    config,
    inputPath,
    outputPath,
    inspect,
    run,
    progress,
    progressWarning,
    result,
    outputMeta,
    starting,
    busyAction,
    error,
    runActive,
    inspectValid,
    canStart:
      health.reachable &&
      inspectValid &&
      !starting &&
      !runActive &&
      !controllerBusy &&
      busyAction === null,
    startBlockedReason,
    setInputPath,
    setOutputPath,
    inspectPsd,
    start,
    cancel,
    retry,
    refreshOutput,
    dismissError,
  };
}
