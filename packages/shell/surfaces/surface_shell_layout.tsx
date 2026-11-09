import type { ReactNode } from "react";
import type { HealthView } from "../../shared/api/taxonomy_shared_api_vo";

export interface AppProps {
  health: HealthView;
  statusSlot: ReactNode;
  inputSlot: ReactNode;
  configSlot: ReactNode;
  runSlot: ReactNode;
  progressSlot: ReactNode;
  outputSlot: ReactNode;
  errorSlot: ReactNode;
  queueSlot?: ReactNode;
  gallerySlot?: ReactNode;
  studioSlot?: ReactNode;
}

/**
 * Passive layout surface (role: layout). Renders only slot props and imports
 * Taxonomy types exclusively. §10 forbids passive surfaces from importing
 * other surface files, so StatusBar is passed in as `statusSlot` from the
 * composition root rather than imported here.
 */
export function App({
  // health is exposed for future use; slots carry the rendered panels.
  health: _health,
  statusSlot,
  inputSlot,
  configSlot,
  runSlot,
  progressSlot,
  outputSlot,
  errorSlot,
  queueSlot,
  gallerySlot,
  studioSlot,
}: AppProps) {
  return (
    <main className="app">
      <h1>PSD Timelapse — Web UI</h1>
      {statusSlot}
      <div className="grid">
        {inputSlot}
        {configSlot}
        {runSlot}
        {progressSlot}
        {outputSlot}
      </div>
      {gallerySlot}
      {queueSlot}
      {studioSlot}
      {errorSlot}
    </main>
  );
}
