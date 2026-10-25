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

import {
  API_BASE,
  POLL_INTERVAL_MS,
  ApiClient,
  toErrorSignal,
} from "./shell/src/capabilities_shell_api_client";
import { DashboardOrchestrator } from "./shell/src/agent_dashboard_orchestrator";
import { useDashboard } from "./shell/src/surface_dashboard_state_hook";
import { App } from "./shell/src/surface_shell_layout";

import { ConfigPanel as _ConfigPanel } from "./config/src/surface_config_output_component";
import { ErrorPanel as _ErrorPanel } from "./errors/src/surface_error_panel_component";
import { InputPanel as _InputPanel } from "./input/src/surface_input_psd_component";
import { OutputPanel as _OutputPanel } from "./output/src/surface_output_download_component";
import { ProgressPanel as _ProgressPanel } from "./progress/src/surface_progress_bar_component";
import { RunControls as _RunControls } from "./run/src/surface_run_controls_component";
import { StatusBar as _StatusBar } from "./shell/src/surface_shell_status_component";
import type { DashboardController } from "./shared/api/contract_dashboard_aggregate";

// Registry ensures every surface is reachable from this *_entry file (AES506).
export const registry = {
  StatusBar: _StatusBar,
  InputPanel: _InputPanel,
  ConfigPanel: _ConfigPanel,
  RunControls: _RunControls,
  ProgressPanel: _ProgressPanel,
  OutputPanel: _OutputPanel,
  ErrorPanel: _ErrorPanel,
  toErrorSignal: toErrorSignal,
};

function DashboardRoot() {
  const orchestrator = useMemo(() => {
    const apiClient = new ApiClient(API_BASE);
    return new DashboardOrchestrator(
      apiClient,
      API_BASE,
      toErrorSignal,
      POLL_INTERVAL_MS,
    );
  }, []);

  const ctrl = useDashboard(orchestrator);
  const fullCtrl = orchestrator as unknown as DashboardController;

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
      onSetInput: (p: string) => fullCtrl.setInputPath(p),
      onSetOutput: (p: string) => fullCtrl.setOutputPath(p),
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
  });
}

createRoot(document.getElementById("root") as HTMLElement).render(
  createElement(StrictMode, null, createElement(DashboardRoot)),
);
