/**
 * React context for the PSD Timelapse client aggregate.
 *
 * Exports a `<ClientProvider>` that supplies `IClientAggregate` to all
 * descendant smart surfaces, plus hooks:
 *   - `useClient()`        — throws if called outside a provider.
 *   - `useOptionalClient()` — returns null when no provider is present.
 *   - `useRenderProgress(runId)` — subscribes to `watchProgress` and
 *     exposes `{ status, stage, progress, result, error }`.
 *
 * Smart containers import this module; passive surfaces never do.
 */

import {
  createContext,
  useContext,
  useState,
  useEffect,
  type ReactNode,
} from "react";
import type { IClientAggregate } from "@shared/client/contract_client_aggregate";
import type { ProgressSnapshotVO, RenderOutputMetaVO } from "@shared/client/taxonomy_client_vo";

/**
 * Error thrown when a hook requires a `ClientProvider` ancestor but none
 * is present in the component tree.
 */
class ClientProviderMissingError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ClientProviderMissingError";
  }
}

const ClientContext = createContext<IClientAggregate | null>(null);

export interface ClientProviderProps {
  readonly client: IClientAggregate;
  readonly children: ReactNode;
}

export function ClientProvider({ client, children }: ClientProviderProps) {
  return <ClientContext.Provider value={client}>{children}</ClientContext.Provider>;
}

export function useClient(): IClientAggregate {
  const client = useContext(ClientContext);
  if (!client) throw new ClientProviderMissingError("useClient must be used within a ClientProvider");
  return client;
}

export function useOptionalClient(): IClientAggregate | null {
  return useContext(ClientContext);
}

interface RenderProgressState {
  readonly status: "idle" | "connecting" | "open" | "closed" | "error";
  readonly stage: string | null;
  readonly progress: ProgressSnapshotVO | null;
  readonly result: RenderOutputMetaVO | null;
  readonly error: Error | null;
}

export function useRenderProgress(
  runId: string | null,
  client?: IClientAggregate,
): RenderProgressState {
  const contextClient = useOptionalClient();
  const aggregate = client ?? contextClient;

  const [state, setState] = useState<RenderProgressState>({
    status: "idle",
    stage: null,
    progress: null,
    result: null,
    error: null,
  });

  useEffect(() => {
    if (!runId || !aggregate) return;

    const result = aggregate.execute({
      operation: "watch_progress",
      runId: { value: runId },
      onStatus: (status) => setState((prev) => ({ ...prev, status })),
      onState: (stageObj) => setState((prev) => ({ ...prev, stage: stageObj.stage })),
      onProgress: (snapshot) => {
        setState((prev) => ({ ...prev, progress: snapshot, error: null }));
      },
      onComplete: (meta) => {
        setState((prev) => ({ ...prev, result: meta, error: null, status: "closed" }));
      },
      onError: (err) => {
        setState((prev) => ({
          ...prev,
          error: err,
          progress: null,
          stage: null,
          status: "error",
        }));
      },
    });

    return () => result.unsubscribe?.();
  }, [aggregate, runId]);

  return state;
}
