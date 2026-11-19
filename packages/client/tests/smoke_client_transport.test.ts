/**
 * Smoke tests for the client transport layer.
 *
 * AES704 category: smoke_ — App boots + responds.
 */

import { describe, expect, it } from "vitest";
import { ClientTransport } from "../src/capabilities_client_transport.js";

describe("ClientTransport smoke", () => {
  it("boots the transport without errors", async () => {
    const transport = new ClientTransport();
    expect(transport).toBeDefined();
  });
});
