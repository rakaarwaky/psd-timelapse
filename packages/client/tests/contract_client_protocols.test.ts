/**
 * Contract category (AES704): protocol/trait/interface impl exists.
 * Client contracts are implemented by capabilities and agent files.
 */

import { describe, expect, it } from "vitest";
import { ApiClient } from "../src/capabilities_shell_api_client";
import { ErrorHandling } from "../src/capabilities_error_handling";

describe("client contracts", () => {
  it("IDashboardApiProtocol and IErrorHandlingProtocol are implementable and resolvable", () => {
    expect(typeof ApiClient).toBe("function");
    expect(typeof ErrorHandling).toBe("function");
    const client = new ApiClient();
    const handler = new ErrorHandling();
    expect(client).toBeDefined();
    expect(handler).toBeDefined();
  });
});
