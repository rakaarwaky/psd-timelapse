/**
 * Aggregate contract for the PSD Timelapse psd feature.
 *
 * `IPsdAggregate` is the single entry point over this feature. It
 * exposes exactly one `execute(...)` method that dispatches on the
 * operation field of `PsdExecuteInput`. All subsystem-specific
 * method signatures live in `contract_psd_protocol.ts`.
 *
 * AES402 contract role — aggregate hides capabilities from surfaces;
 * mandatory import of taxonomy.
 */

import type { PsdExecuteInput, PsdExecuteOutput } from "./taxonomy_psd_vo.js";

export interface IPsdAggregate {
  /** Single dispatch entry point over all psd operations. */
  execute(input: PsdExecuteInput): Promise<PsdExecuteOutput>;
}
