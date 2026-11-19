/**
 * Aggregate contract for the PSD Timelapse client transport layer.
 *
 * `IClientAggregate` is the single entry point over this feature. It
 * exposes exactly one `execute(...)` method that dispatches on the
 * operation field of `ClientExecuteInput`. All subsystem-specific
 * method signatures live in `contract_client_protocol.ts`.
 */

import type {
  ClientExecuteInput,
  ClientExecuteOutput,
} from "./taxonomy_client_vo.js";

export interface IClientAggregate {
  /** Single dispatch entry point over all client transport operations. */
  execute(input: ClientExecuteInput): Promise<ClientExecuteOutput>;
}
