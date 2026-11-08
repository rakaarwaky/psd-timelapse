/**
 * Dashboard composition root.
 *
 * Wires the HTTP controller to the state hook (classic DI: root assembles,
 * hook consumes) and mounts the shell layout. The passive surfaces are
 * re-exported here so each stays reachable from this *_entry file; the layout
 * renders them from its own tree, so there is no behavior change.
 */

import { StrictMode, createElement, useMemo } from "react";
import { createRoot } from "react-dom/client";

import { useDashboard } from "./shell/surfaces/surface_dashboard_state_hook";
import { App } from "./shell/surfaces/surface_shell_layout";
import { QueueSurface, type QueuedItem, type CompletedItem } from "@queue/surface_queue_component";

import { ConfigPanel as _ConfigPanel } from "./config/src/surface_config_output_component";
import { ErrorPanel as _ErrorPanel } from "./errors/src/surface_error_panel_component";
import { InputPanel as _InputPanel } from "./input/src/surface_input_psd_component";
import { OutputPanel as _OutputPanel } from "./output/src/surface_output_download_component";
import { ProgressPanel as _ProgressPanel } from "./progress/src/surface_progress_bar_component";
import { RunControls as _RunControls } from "./run/src/surface_run_controls_component";
import { StatusBar as _StatusBar } from "./shell/surfaces/surface_shell_status_component";
import type { IDashboardAggregate } from "./shared/api/contract_dashboard_aggregate";
import type {
  InputPath,
  OutputPath,
} from "./shared/api/taxonomy_shared_api_vo";
import { createWebDependencies } from "./root_web_container";

// Registry ensures every surface is reachable from this *_entry file (AES506).
import { toErrorSignal } from "./shared/src/shell/utility_error_signal_converter";
export { toErrorSignal };

export const registry = {
  StatusBar: _StatusBar,
  InputPanel: _InputPanel,
  ConfigPanel: _ConfigPanel,
  RunControls: _RunControls,
  ProgressPanel: _ProgressPanel,
  OutputPanel: _OutputPanel,
  ErrorPanel: _ErrorPanel,
};

// Static module-level empty arrays so QueueSurface receives stable references
// across renders (preserves shallow-memoization reference equality).
const EMPTY_QUEUED: readonly QueuedItem[] = [];
const EMPTY_COMPLETED: readonly CompletedItem[] = [];

function DashboardRoot() {
  const { orchestrator } = useMemo(() => createWebDependencies(), []);

  const ctrl = useDashboard(orchestrator);
  const fullCtrl = orchestrator as unknown as IDashboardAggregate;

  return createElement(App, {
    health: ctrl.health,
    statusSlot: createElement(_StatusBar, {
      health: ctrl.health,
      run: ctrl.run,
      progress: ctrl.progress,
      baseUrl: ctrl.baseUrl,
    }),
    inputSlot: createElement(_InputPanel, {
      snapshot: ctrl,
      onInspect: () => void fullCtrl.inspectPsd(),
      onSetInput: (p: string) =>
        fullCtrl.setInputPath(p as unknown as InputPath),
      onSetOutput: (p: string) =>
        fullCtrl.setOutputPath(p as unknown as OutputPath),
    }),
    configSlot: createElement(_ConfigPanel, { config: ctrl.config }),
    runSlot: createElement(_RunControls, { ctrl: fullCtrl }),
    progressSlot: createElement(_ProgressPanel, {
      run: ctrl.run,
      progress: ctrl.progress,
      warning: ctrl.progressWarning,
    }),
    outputSlot: createElement(_OutputPanel, {
      run: ctrl.run,
      result: ctrl.result,
      meta: ctrl.outputMeta,
      baseUrl: ctrl.baseUrl,
      onRefresh: () => void fullCtrl.refreshOutput(),
    }),
    errorSlot: createElement(_ErrorPanel, {
      error: ctrl.error,
      onDismiss: () => fullCtrl.dismissError(),
    }),
    queueSlot: createElement(QueueSurface, {
      active: { run: ctrl.run, progress: ctrl.progress },
      queued: EMPTY_QUEUED,
      completed: EMPTY_COMPLETED,
      onPause: () => void fullCtrl.execute({ operation: "cancel" }),
      onCancel: (runId: string) => {
        if (ctrl.run && runId === ctrl.run.run_id) {
          void fullCtrl.execute({ operation: "cancel" });
        }
      },
    }),
  });
}

createRoot(document.getElementById("root") as HTMLElement).render(
  createElement(StrictMode, null, createElement(DashboardRoot)),
);
