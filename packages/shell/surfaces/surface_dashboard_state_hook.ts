/**
 * Utility surface (role: hook). Imports Taxonomy types only (§10).
 * `DashboardOrchestratorLifecycle` is a structural interface defined in
 * `taxonomy_shared_api_vo.ts` — it covers exactly the three orchestrator
 * methods the hook drives, without naming the Contract aggregate.
 */

import { useEffect, useState } from "react";
import type {
  DashboardOrchestratorLifecycle,
  DashboardSnapshot,
} from "../../shared/api/taxonomy_shared_api_vo";

export function useDashboard(
  orchestrator: DashboardSnapshot & DashboardOrchestratorLifecycle,
): DashboardSnapshot & DashboardOrchestratorLifecycle {
  const [, setTick] = useState(0);

  useEffect(() => {
    orchestrator.startPolling();
    const unsubscribe = orchestrator.subscribe(() => setTick((t) => t + 1));
    return () => {
      unsubscribe();
      orchestrator.stopPolling();
    };
  }, [orchestrator]);

  return orchestrator;
}
