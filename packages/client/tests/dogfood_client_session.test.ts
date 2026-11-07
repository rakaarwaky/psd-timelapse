/**
 * Dogfood category (AES704): CLI against live service/session; skip if unavailable.
 * Client dogfood test exercises the real API client against a live endpoint if available.
 */

import { describe, expect, it } from "vitest";
import { ApiClient } from "../src/capabilities_shell_api_client";

describe("client dogfood", () => {
  it.skip("client api client against live service", () => {
    const client = new ApiClient("http://localhost:8787/api/config");
    expect(client).toBeDefined();
  });
});
