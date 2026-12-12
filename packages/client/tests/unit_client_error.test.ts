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
    const error = new ClientError({ value: "Base failure" });
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error.name).toBe("ClientError");
    expect(error.message).toBe("Base failure");
  });

  it("applies default properties", () => {
    const error = new ClientError({ value: "Default check" });
    expect(error.code?.value).toBe("CLIENT_ERROR");
    expect(error.retryable.value).toBe(false);
    expect(error.status).toBeUndefined();
  });

  it("accepts custom code, retryable flag, status, and cause", () => {
    const cause = new Error("root cause");
    const error = new ClientError(
      { value: "Custom" },
      { value: "CUSTOM_CODE" },
      { value: true },
      { value: 418 },
      { value: cause },
    );
    expect(error.code?.value).toBe("CUSTOM_CODE");
    expect(error.retryable.value).toBe(true);
    expect(error.status?.value).toBe(418);
    expect(error.cause).toBe(cause);
  });
});

describe("ApiTransportError", () => {
  it("inherits from ClientError and Error", () => {
    const error = new ApiTransportError(
      { value: "Not found" },
      { value: "NOT_FOUND" },
      { value: 404 },
    );
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error).toBeInstanceOf(ApiTransportError);
    expect(error.name).toBe("ApiTransportError");
    expect(error.status?.value).toBe(404);
  });

  it("defaults retryable to false for 4xx statuses", () => {
    const error400 = new ApiTransportError(
      { value: "Bad request" },
      { value: "BAD_REQUEST" },
      { value: 400 },
    );
    expect(error400.retryable.value).toBe(false);

    const error404 = new ApiTransportError(
      { value: "Not found" },
      { value: "NOT_FOUND" },
      { value: 404 },
    );
    expect(error404.retryable.value).toBe(false);

    const error422 = new ApiTransportError(
      { value: "Unprocessable" },
      { value: "UNPROCESSABLE" },
      { value: 422 },
    );
    expect(error422.retryable.value).toBe(false);
  });

  it("defaults retryable to true for 5xx statuses", () => {
    const error500 = new ApiTransportError(
      { value: "Server error" },
      { value: "SERVER_ERROR" },
      { value: 500 },
    );
    expect(error500.retryable.value).toBe(true);

    const error502 = new ApiTransportError(
      { value: "Bad gateway" },
      { value: "BAD_GATEWAY" },
      { value: 502 },
    );
    expect(error502.retryable.value).toBe(true);

    const error503 = new ApiTransportError(
      { value: "Unavailable" },
      { value: "UNAVAILABLE" },
      { value: 503 },
    );
    expect(error503.retryable.value).toBe(true);
  });

  it("respects explicit retryable overrides for both 4xx and 5xx", () => {
    const error429 = new ApiTransportError(
      { value: "Rate limited" },
      { value: "RATE_LIMITED" },
      { value: 429 },
      { value: true },
    );
    expect(error429.retryable.value).toBe(true);

    const error500NonRetryable = new ApiTransportError(
      { value: "Fatal server error" },
      { value: "FATAL_ERROR" },
      { value: 500 },
      { value: false },
    );
    expect(error500NonRetryable.retryable.value).toBe(false);
  });

  it("stores optional stage and cause parameters", () => {
    const cause = new Error("connection dropped");
    const error = new ApiTransportError(
      { value: "Planning error" },
      { value: "PLAN_FAILED" },
      { value: 500 },
      { value: true },
      { value: "planning" },
      { value: cause },
    );
    expect(error.stage?.value).toBe("planning");
    expect(error.cause).toBe(cause);
  });
});

describe("NetworkConnectionError", () => {
  it("inherits from ClientError and sets retryable to true", () => {
    const error = new NetworkConnectionError({ value: "Network down" });
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error).toBeInstanceOf(NetworkConnectionError);
    expect(error.name).toBe("NetworkConnectionError");
    expect(error.code?.value).toBe("NETWORK_CONNECTION_ERROR");
    expect(error.retryable.value).toBe(true);
    expect(error.status).toBeUndefined();
  });

  it("preserves optional cause parameter", () => {
    const cause = new TypeError("Failed to fetch");
    const error = new NetworkConnectionError(
      { value: "Fetch failure" },
      { value: cause },
    );
    expect(error.cause).toBe(cause);
  });
});

describe("ServerStreamError", () => {
  it("inherits from ClientError and sets retryable to true", () => {
    const error = new ServerStreamError({
      value: "SSE connection closed unexpectedly",
    });
    expect(error).toBeInstanceOf(Error);
    expect(error).toBeInstanceOf(ClientError);
    expect(error).toBeInstanceOf(ServerStreamError);
    expect(error.name).toBe("ServerStreamError");
    expect(error.code?.value).toBe("STREAM_ERROR");
    expect(error.retryable.value).toBe(true);
    expect(error.status).toBeUndefined();
  });

  it("preserves optional cause parameter", () => {
    const cause = new Error("Stream aborted");
    const error = new ServerStreamError(
      { value: "Stream failure" },
      { value: cause },
    );
    expect(error.cause).toBe(cause);
  });
});
