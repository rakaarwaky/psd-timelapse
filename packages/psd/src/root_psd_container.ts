/**
 * DI composition root for the PSD Timelapse psd feature.
 *
 * `createPsdAggregate` is the single wiring entry point that surfaces
 * consume. It constructs the four capabilities and the orchestrator in
 * one pass with no global mutable state, wiring every capability into
 * the `IPsdAggregate` facade (AES503/AES505 orphan compliance).
 *
 * No parse-result caching: the aggregate is stateless by design and a
 * `File` carries no stable identity across calls, so re-validating the
 * same upload intentionally re-reads and re-parses (issue PSD-S5-008).
 */

import type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";
import { PsdValidate } from "./capabilities_psd_validate.js";
import { PsdLayerRearrange } from "./capabilities_psd_layer_rearrange.js";
import { PsdLayerVisibility } from "./capabilities_psd_layer_visibility.js";
import { PsdLayerRemove } from "./capabilities_psd_layer_remove.js";
import { PsdOrchestrator } from "./agent_psd_orchestrator.js";

// ─── Block 1: Module Declaration ───

// ─── Block 2: Module Contract ───

export function createPsdAggregate(): IPsdAggregate {
  const validate = new PsdValidate();
  const rearrange = new PsdLayerRearrange();
  const visibility = new PsdLayerVisibility();
  const remove = new PsdLayerRemove();
  return new PsdOrchestrator({ validate, rearrange, visibility, remove });
}
