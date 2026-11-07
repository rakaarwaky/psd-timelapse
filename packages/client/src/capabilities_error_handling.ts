/**
 * Error-handling capability.
 *
 * Implements the IErrorHandlingProtocol seam so the orchestrator can normalise
 * thrown values into structured `ApiErrorSignal` carriers without doing I/O
 * itself. Lives in its own capabilities file per AES403 (one protocol per file).
 */

import type { IErrorHandlingProtocol } from "../../shared/api/contract_error_handler_protocol";
import type {
  ApiErrorSignal,
  ApiState,
} from "../../shared/api/taxonomy_shared_api_vo";
import { toErrorSignal } from "../../shared/src/shell/utility_error_signal_converter";

/** Block 1: Struct/class definitions — data types and error carriers. */

/** Outbound port implementation: consumes the error-handling seam so the
 *  error protocol stays resolvable from the container (AES502). */
export class ErrorHandling implements IErrorHandlingProtocol {
  handle(err: unknown, stage?: ApiState): ApiErrorSignal {
    return toErrorSignal(err, stage ?? "api");
  }

  toErrorSignal(err: unknown, stage?: ApiState): ApiErrorSignal {
    return this.handle(err, stage);
  }
}

/** Block 2: Protocol trait implementation — implements IErrorHandlingProtocol. */

/** Block 3: Constructors, Std Traits, Helpers — pure utility functions. */
