/**
 * Dashboard composition root.
 *
 * Wires the HTTP controller to the state hook (classic DI: root assembles,
 * hook consumes) and mounts the shell layout. The passive surfaces are
 * re-exported here so each stays reachable from this *_entry file; the layout
 * renders them from its own tree, so there is no behavior change.
 */

import { StrictMode, createElement } from "react";
import { createRoot } from "react-dom/client";

import { API_BASE, api, toErrorSignal } from "./surface_dashboard_api_controller";
import { App } from "./surface_dashboard_shell_layout";
import { useDashboard } from "./surface_dashboard_state_hook";
import type { DashboardDeps } from "./taxonomy_dashboard_api_vo";

import { ConfigPanel as _ConfigPanel } from "./surface_dashboard_config_component";
import { ErrorPanel as _ErrorPanel } from "./surface_dashboard_error_component";
import { InputPanel as _InputPanel } from "./surface_dashboard_input_component";
import { OutputPanel as _OutputPanel } from "./surface_dashboard_output_component";
import { ProgressPanel as _ProgressPanel } from "./surface_dashboard_progress_component";
import { RunControls as _RunControls } from "./surface_dashboard_run_controls_component";
import { StatusBar as _StatusBar } from "./surface_dashboard_status_component";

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

function createDashboardDeps(): DashboardDeps {
  return { api: api, baseUrl: API_BASE, toErrorSignal: toErrorSignal };
}

function Dashboard() {
  const ctrl = useDashboard(createDashboardDeps());
  return createElement(App, { ctrl });
}

createRoot(document.getElementById("root") as HTMLElement).render(
  createElement(StrictMode, null, createElement(Dashboard)),
);
