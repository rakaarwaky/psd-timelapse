import type { DashboardController } from "./taxonomy_dashboard_api_vo";
import "./styles.css";
import { ConfigPanel } from "./surface_dashboard_config_component";
import { ErrorPanel } from "./surface_dashboard_error_component";
import { InputPanel } from "./surface_dashboard_input_component";
import { OutputPanel } from "./surface_dashboard_output_component";
import { ProgressPanel } from "./surface_dashboard_progress_component";
import { RunControls } from "./surface_dashboard_run_controls_component";
import { StatusBar } from "./surface_dashboard_status_component";

/** P2 local admin dashboard shell. All state comes from the local Python API. */
export function App({ ctrl }: { ctrl: DashboardController }) {
  return (
    <main className="app">
      <h1>PSD Timelapse — Local Admin Dashboard</h1>
      <StatusBar ctrl={ctrl} />
      <div className="grid">
        <InputPanel ctrl={ctrl} />
        <ConfigPanel ctrl={ctrl} />
        <RunControls ctrl={ctrl} />
        <ProgressPanel ctrl={ctrl} />
        <OutputPanel ctrl={ctrl} />
      </div>
      <ErrorPanel ctrl={ctrl} />
    </main>
  );
}
