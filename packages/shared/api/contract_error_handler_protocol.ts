/**
 * Error-handling seam protocol.
 *
 * Implemented by a capabilities-layer object, consumed by the Agent
 * orchestrator to normalise thrown values into structured
 * `ApiErrorSignal` carriers without doing I/O itself.
 */
import type { ApiErrorSignal, ApiState } from "./taxonomy_shared_api_vo";

export interface IErrorHandlingProtocol {
  handle(err: unknown, stage?: ApiState): ApiErrorSignal;
}
