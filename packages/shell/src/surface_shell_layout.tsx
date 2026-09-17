import type { DashboardController } from "@shared/taxonomy_shared_api_vo";
import { ConfigPanel } from "@config/surface_config_output_component";
import { ErrorPanel } from "@errors/surface_error_panel_component";
import { InputPanel } from "@input/surface_input_psd_component";
import { OutputPanel } from "@output/surface_output_download_component";
import { ProgressPanel } from "@progress/surface_progress_bar_component";
import { RunControls } from "@run/surface_run_controls_component";
import { StatusBar } from "./surface_shell_status_component";

/** Web UI shell. All state comes from the Python API. */
export function App({ ctrl }: { ctrl: DashboardController }) {
  return (
    <main className="app">
      <h1>PSD Timelapse — Web UI</h1>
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
