/**
 * Dogfood tests for the client transport layer.
 *
 * AES704 category: dogfood_ — CLI against live service/session; skip if unavailable.
 */

import { describe, expect, it } from "vitest";
import { ClientTransport } from "../src/capabilities_client_transport.js";

describe("ClientTransport dogfood", () => {
  it("constructs a transport with default base URL", async () => {
    const transport = new ClientTransport();
    expect(transport).toBeInstanceOf(ClientTransport);
  });
});
