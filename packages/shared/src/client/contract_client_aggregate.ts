/**
 * Aggregate contract for the PSD Timelapse client transport layer.
 *
 * `IClientAggregate` is the single facade that surfaces consume. It
 * composes every subsystem protocol into one dependency the DI
 * container wires once. `execute(...)` is the single dispatch entry
 * point over the feature.
 *
 * AES402: exactly one public `execute` entry point; all signatures
 * speak taxonomy VOs, never TS primitives.
 */

import type {
  ClientExecuteInput,
  ClientExecuteOutput,
} from "./taxonomy_client_vo.js";

export interface IClientAggregate {
  /** Single dispatch entry point over all client transport operations. */
  execute(input: ClientExecuteInput): Promise<ClientExecuteOutput>;
}