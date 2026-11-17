/**
 * Unit tests for client error taxonomy hierarchy.
 *
 * Asserts property defaults, error codes, prototype inheritance,
 * cause forwarding, and retryable status heuristics.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import {
  ApiTransportError,
  ClientError,
  NetworkConnectionError,
  ServerStreamError,
} from "../../shared/src/client/taxonomy_client_error.js";

describe("ClientError", () => {
  it("inherits from native JavaScript Error", () => {
    const error = new ClientError("Base failure");
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error.name).toBe("ClientError");
    expect(error.message).toBe("Base failure");
  });

  it("applies default properties", () => {
    const error = new ClientError("Default check");
    expect(error.code).toBe("CLIENT_ERROR");
    expect(error.retryable).toBe(false);
    expect(error.status).toBeUndefined();
  });

  it("accepts custom code, retryable flag, status, and cause", () => {
    const cause = new Error("root cause");
    const error = new ClientError("Custom", "CUSTOM_CODE", true, 418, cause);
    expect(error.code).toBe("CUSTOM_CODE");
    expect(error.retryable).toBe(true);
    expect(error.status).toBe(418);
    expect(error.cause).toBe(cause);
  });
});

describe("ApiTransportError", () => {
  it("inherits from ClientError and Error", () => {
    const error = new ApiTransportError("Not found", "NOT_FOUND", 404);
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error).toBeInstanceOf(ApiTransportError);
    expect(error.name).toBe("ApiTransportError");
    expect(error.status).toBe(404);
  });

  it("defaults retryable to false for 4xx statuses", () => {
    const error400 = new ApiTransportError("Bad request", "BAD_REQUEST", 400);
    expect(error400.retryable).toBe(false);

    const error404 = new ApiTransportError("Not found", "NOT_FOUND", 404);
    expect(error404.retryable).toBe(false);

    const error422 = new ApiTransportError("Unprocessable", "UNPROCESSABLE", 422);
    expect(error422.retryable).toBe(false);
  });

  it("defaults retryable to true for 5xx statuses", () => {
    const error500 = new ApiTransportError("Server error", "SERVER_ERROR", 500);
    expect(error500.retryable).toBe(true);

    const error502 = new ApiTransportError("Bad gateway", "BAD_GATEWAY", 502);
    expect(error502.retryable).toBe(true);

    const error503 = new ApiTransportError("Unavailable", "UNAVAILABLE", 503);
    expect(error503.retryable).toBe(true);
  });

  it("respects explicit retryable overrides for both 4xx and 5xx", () => {
    const error429 = new ApiTransportError("Rate limited", "RATE_LIMITED", 429, true);
    expect(error429.retryable).toBe(true);

    const error500NonRetryable = new ApiTransportError(
      "Fatal server error",
      "FATAL_ERROR",
      500,
      false,
    );
    expect(error500NonRetryable.retryable).toBe(false);
  });

  it("stores optional stage and cause parameters", () => {
    const cause = new Error("connection dropped");
    const error = new ApiTransportError(
      "Planning error",
      "PLAN_FAILED",
      500,
      true,
      "planning",
      cause,
    );
    expect(error.stage).toBe("planning");
    expect(error.cause).toBe(cause);
  });
});

describe("NetworkConnectionError", () => {
  it("inherits from ClientError and sets retryable to true", () => {
    const error = new NetworkConnectionError("Network down");
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error).toBeInstanceOf(NetworkConnectionError);
    expect(error.name).toBe("NetworkConnectionError");
    expect(error.code).toBe("NETWORK_CONNECTION_ERROR");
    expect(error.retryable).toBe(true);
    expect(error.status).toBeUndefined();
  });

  it("preserves optional cause parameter", () => {
    const cause = new TypeError("Failed to fetch");
    const error = new NetworkConnectionError("Fetch failure", cause);
    expect(error.cause).toBe(cause);
  });
});

describe("ServerStreamError", () => {
  it("inherits from ClientError and sets retryable to true", () => {
    const error = new ServerStreamError("SSE connection closed unexpectedly");
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error).toBeInstanceOf(ServerStreamError);
    expect(error.name).toBe("ServerStreamError");
    expect(error.code).toBe("STREAM_ERROR");
    expect(error.retryable).toBe(true);
    expect(error.status).toBeUndefined();
  });

  it("preserves optional cause parameter", () => {
    const cause = new Error("Stream aborted");
    const error = new ServerStreamError("Stream failure", cause);
    expect(error.cause).toBe(cause);
  });
});
