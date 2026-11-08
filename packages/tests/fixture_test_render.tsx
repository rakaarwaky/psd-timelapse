import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

import { createWebDependencies } from "../root_web_container";
import { App } from "../shell/surfaces/surface_shell_layout";
import { useDashboard } from "../shell/surfaces/surface_dashboard_state_hook";
import { FIXTURES, MockApi } from "./fixture_test_api";

import { ConfigPanel } from "../config/src/surface_config_output_component";
import { ErrorPanel } from "../errors/src/surface_error_panel_component";
import { InputPanel } from "../input/src/surface_input_psd_component";
import { OutputPanel } from "../output/src/surface_output_download_component";
import { ProgressPanel } from "../progress/src/surface_progress_bar_component";
import { RunControls } from "../run/src/surface_run_controls_component";
import { StatusBar } from "../shell/surfaces/surface_shell_status_component";
import { QueueSurface } from "@queue/surface_queue_component";
import { createElement } from "react";
import type { IDashboardAggregate } from "../shared/api/contract_dashboard_aggregate";
import type {
  InputPath,
  OutputPath,
} from "../shared/api/taxonomy_shared_api_vo";

/**
 * The dashboard polls on setInterval, so the suite fakes timers to make polling
 * deterministic. A frozen clock has a cost: anything that awaits a timer of its
 * own deadlocks, because nothing is left to move time forward. Two things do:
 * userEvent (it always awaits one internal timer per interaction, even with
 * `delay: null`) and RTL's `waitFor`/`findBy*` (it polls on an interval).
 *
 * `drive` is the single remedy used everywhere: it keeps nudging the fake clock
 * until the pending promise settles. The first windows advance 0ms, which is all
 * an interaction normally needs and cannot elapse a poll interval; escalation
 * only happens while something is genuinely still pending, so a healthy test
 * never drifts the clock by accident.
 */
const ZERO_WINDOWS = 6;
const ESCALATE_MS = 50;
const ESCALATE_WINDOWS = 30; // > RTL's 1000ms asyncUtilTimeout, so waitFor still reports its own error

/** Advance the fake clock by `ms` and flush the microtask queue inside act(). */
async function nudge(ms: number): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
    await Promise.resolve();
  });
}

export async function tick(ms = 1000): Promise<void> {
  await nudge(ms);
  await nudge(0);
}

/** Await `pending` while keeping the fake clock moving so it can settle. */
export async function drive<T>(pending: Promise<T>): Promise<T> {
  let settled = false;
  const mark = (): void => {
    settled = true;
  };
  void pending.then(mark, mark);
  for (let i = 0; i < ZERO_WINDOWS + ESCALATE_WINDOWS; i++) {
    if (settled) break;
    await nudge(i < ZERO_WINDOWS ? 0 : ESCALATE_MS);
  }
  if (!settled) {
    throw new Error(
      `drive(): promise did not settle after ${ZERO_WINDOWS} zero-advance windows and ` +
        `${ESCALATE_WINDOWS} × ${ESCALATE_MS}ms of fake time`,
    );
  }
  return pending;
}

type RealUser = ReturnType<typeof userEvent.setup>;

/** userEvent surface used by the suite, with every action driven on the fake clock. */
export interface DashboardUser {
  click: (...args: Parameters<RealUser["click"]>) => Promise<void>;
  dblClick: (...args: Parameters<RealUser["dblClick"]>) => Promise<void>;
  type: (...args: Parameters<RealUser["type"]>) => Promise<void>;
  clear: (...args: Parameters<RealUser["clear"]>) => Promise<void>;
  keyboard: (...args: Parameters<RealUser["keyboard"]>) => Promise<void>;
  tab: (...args: Parameters<RealUser["tab"]>) => Promise<void>;
}

function drivenUser(user: RealUser): DashboardUser {
  return {
    click: (...args) => drive(user.click(...args)),
    dblClick: (...args) => drive(user.dblClick(...args)),
    type: (...args) => drive(user.type(...args)),
    clear: (...args) => drive(user.clear(...args)),
    keyboard: (...args) => drive(user.keyboard(...args)),
    tab: (...args) => drive(user.tab(...args)),
  };
}

export function installFetch(api: MockApi): void {
  vi.stubGlobal("fetch", api.fetch);
}

/**
 * Default happy-route scaffolding; pass defaults:false to register every route yourself (before render).
 * A route the test already registered is never overwritten: `MockApi.on` replaces the whole
 * responder queue, so blindly stubbing would silently discard a test's own scenario.
 */
export function stubDefaults(api: MockApi): void {
  if (!api.has("GET /api/health")) {
    api.on("GET /api/health", () => ({
      body: FIXTURES.health(api.controllerState),
    }));
  }
  if (!api.has("GET /api/config")) {
    api.on("GET /api/config", { body: FIXTURES.config });
  }
  if (!api.has("POST /api/inspect")) {
    api.on("POST /api/inspect", { body: FIXTURES.inspectOk });
  }
}

export function setupDashboard(
  apiMock: MockApi,
  opts: { defaults?: boolean } = {},
): DashboardUser {
  installFetch(apiMock);
  if (opts.defaults !== false) stubDefaults(apiMock);
  vi.useFakeTimers({
    toFake: ["setTimeout", "setInterval", "clearInterval", "clearTimeout"],
  });

  const { orchestrator } = createWebDependencies();

  function TestRoot() {
    const ctrl = useDashboard(orchestrator);
    const fullCtrl = orchestrator as unknown as IDashboardAggregate;
    return createElement(App, {
      health: ctrl.health,
      statusSlot: createElement(StatusBar, {
        health: ctrl.health,
        run: ctrl.run,
        progress: ctrl.progress,
        baseUrl: ctrl.baseUrl,
      }),
      inputSlot: createElement(InputPanel, {
        snapshot: ctrl,
        onInspect: () => void fullCtrl.inspectPsd(),
        onSetInput: (p: string) =>
          fullCtrl.setInputPath(p as unknown as InputPath),
        onSetOutput: (p: string) =>
          fullCtrl.setOutputPath(p as unknown as OutputPath),
      }),
      configSlot: createElement(ConfigPanel, { config: ctrl.config }),
      runSlot: createElement(RunControls, { ctrl: fullCtrl }),
      progressSlot: createElement(ProgressPanel, {
        run: ctrl.run,
        progress: ctrl.progress,
        warning: ctrl.progressWarning,
      }),
      outputSlot: createElement(OutputPanel, {
        run: ctrl.run,
        result: ctrl.result,
        meta: ctrl.outputMeta,
        baseUrl: ctrl.baseUrl,
        onRefresh: () => void fullCtrl.refreshOutput(),
      }),
      errorSlot: createElement(ErrorPanel, {
        error: ctrl.error,
        onDismiss: () => fullCtrl.dismissError(),
      }),
      queueSlot: createElement(QueueSurface, {
        active: { run: ctrl.run, progress: ctrl.progress },
        queued: [],
        completed: [],
        onPause: () => {},
        onCancel: () => {},
      }),
    });
  }

  render(createElement(TestRoot));
  return drivenUser(userEvent.setup({ delay: null }));
}

/**
 * Walk the UI through inspect -> start, ending with run r1 active.
 * Registers the default success route for POST /api/renders only if the test
 * has not registered its own already.
 */
export async function startRenderThroughUi(
  user: DashboardUser,
  api: MockApi,
): Promise<void> {
  if (!api.has("POST /api/renders")) {
    api.on("POST /api/renders", { body: FIXTURES.handle("r1") });
  }
  await user.type(
    screen.getByLabelText("Local PSD path"),
    "/data/input/art.psd",
  );
  await user.click(screen.getByRole("button", { name: "Inspect PSD" }));
  await tick(0);
  await user.click(screen.getByRole("button", { name: "Start render" }));
  await tick(0);
}
