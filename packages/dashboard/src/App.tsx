import { ConfigPanel } from "./components/ConfigPanel";
import { ErrorPanel } from "./components/ErrorPanel";
import { InputPanel } from "./components/InputPanel";
import { OutputPanel } from "./components/OutputPanel";
import { ProgressPanel } from "./components/ProgressPanel";
import { RunControls } from "./components/RunControls";
import { StatusBar } from "./components/StatusBar";
import { useDashboard } from "./hooks/useDashboard";

/** P2 local admin dashboard shell. All state comes from the local Python API. */
export function App() {
  const ctrl = useDashboard();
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
