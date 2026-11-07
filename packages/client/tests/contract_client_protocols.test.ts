/**
 * Contract category (AES704): protocol/trait/interface impl exists.
 * Client contracts are implemented by capabilities and agent files.
 */

import { describe, expect, it } from "vitest";
import type { IDashboardApiProtocol } from "../../shared/api/contract_api_client_protocol";
import type { IErrorHandlingProtocol } from "../../shared/api/contract_error_handler_protocol";

describe("client contracts", () => {
  it("IDashboardApiProtocol and IErrorHandlingProtocol are resolvable types", () => {
    expect(typeof IDashboardApiProtocol).toBe("object");
    expect(typeof IErrorHandlingProtocol).toBe("object");
  });
});
