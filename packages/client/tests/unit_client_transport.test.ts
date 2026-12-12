/**
 * Unit tests for ClientTransport: fetch parameter passing, JSON decoding,
 * status code handling, error envelope translation, timeout abort path.
 *
 * AES103 prefix: unit_
 */

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ClientTransport } from "../src/capabilities_client_transport.js";
import {
  ApiTransportError,
  NetworkConnectionError,
} from "../../shared/src/client/taxonomy_client_error.js";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function errorEnvelopeResponse(
  status: number,
  code: string,
  message: string,
  stage?: string,
): Response {
  return new Response(
    JSON.stringify({ error: { code, message, ...(stage ? { stage } : {}) } }),
    { status, headers: { "Content-Type": "application/json" } },
  );
}

describe("ClientTransport", () => {
  let transport: ClientTransport;
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    transport = new ClientTransport({ baseUrl: "http://localhost:8000/api" });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("GET requests", () => {
    it("passes correct URL and headers to fetch", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse({ status: "ok" }));

      await transport.get("/health");

      expect(fetchMock).toHaveBeenCalledOnce();
      const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      expect(url).toBe("http://localhost:8000/api/health");
      expect(init.method).toBe("GET");
      expect(init.headers).toEqual({
        "Content-Type": "application/json",
        Accept: "application/json",
      });
      expect(init.body).toBeUndefined();
    });

    it("parses JSON response body", async () => {
      fetchMock.mockResolvedValueOnce(
        jsonResponse({ status: "ok", state: "idle" }),
      );

      const result = await transport.get<{ status: string; state: string }>(
        "/health",
      );

      expect(result).toEqual({ status: "ok", state: "idle" });
    });
  });

  describe("POST requests", () => {
    it("sends JSON body in POST request", async () => {
      fetchMock.mockResolvedValueOnce(
        jsonResponse({
          run_id: "run-1",
          state: "validating",
          input_path: "/test.psd",
        }),
      );

      await transport.post("/inspect", { input_path: "/test.psd" });

      const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      expect(init.method).toBe("POST");
      expect(init.body).toBe('{"input_path":"/test.psd"}');
    });

    it("sends no body when body is undefined", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse({ cancelled: true }));

      await transport.post("/renders/run-1/cancel");

      const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      expect(init.body).toBeUndefined();
    });
  });

  describe("error status codes — not retryable", () => {
    it("throws ApiTransportError with retryable=false for 400", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(400, "VALIDATION_FAILED", "Bad input"),
      );

      await expect(transport.get("/inspect")).rejects.toThrow(
        ApiTransportError,
      );
      try {
        await transport.get("/inspect");
      } catch (err) {
        /* second call for the assertion above */
      }

      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(400, "VALIDATION_FAILED", "Bad input"),
      );
      const err = (await transport
        .get("/inspect")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(false);
      expect(err.status?.value).toBe(400);
    });

    it("throws ApiTransportError with retryable=false for 404", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(404, "NOT_FOUND", "Not found"),
      );

      const err = (await transport
        .get("/renders/missing")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err).toBeInstanceOf(ApiTransportError);
      expect(err.retryable.value).toBe(false);
      expect(err.status?.value).toBe(404);
    });

    it("throws ApiTransportError with retryable=false for 422", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(422, "UNPROCESSABLE", "Validation error"),
      );

      const err = (await transport
        .post("/inspect", {})
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err).toBeInstanceOf(ApiTransportError);
      expect(err.retryable.value).toBe(false);
      expect(err.status?.value).toBe(422);
    });
  });

  describe("error status codes — retryable", () => {
    it("throws ApiTransportError with retryable=true for 408", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(408, "TIMEOUT", "Request timeout"),
      );

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(true);
      expect(err.status?.value).toBe(408);
    });

    it("throws ApiTransportError with retryable=true for 425", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(425, "TOO_EARLY", "Too early"),
      );

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(true);
    });

    it("throws ApiTransportError with retryable=true for 429", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(429, "RATE_LIMITED", "Slow down"),
      );

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(true);
      expect(err.status?.value).toBe(429);
    });

    it("throws ApiTransportError with retryable=true for 500", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(500, "INTERNAL_ERROR", "Server error"),
      );

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(true);
      expect(err.status?.value).toBe(500);
    });

    it("throws ApiTransportError with retryable=true for 502", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(502, "BAD_GATEWAY", "Bad gateway"),
      );

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(true);
      expect(err.status?.value).toBe(502);
    });
  });

  describe("409 conditional retryability", () => {
    it("409 with ACTIVE_JOB_CONFLICT is retryable", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(409, "ACTIVE_JOB_CONFLICT", "Job active"),
      );

      const err = (await transport
        .post("/renders", { input_path: "/test.psd" })
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(true);
      expect(err.code?.value).toBe("ACTIVE_JOB_CONFLICT");
    });

    it("409 with other code is not retryable", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(409, "FILE_EXISTS_CONFLICT", "File exists"),
      );

      const err = (await transport
        .post("/renders", { input_path: "/test.psd" })
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.retryable.value).toBe(false);
    });
  });

  describe("stage preservation", () => {
    it("preserves stage from error envelope", async () => {
      fetchMock.mockResolvedValueOnce(
        errorEnvelopeResponse(
          500,
          "RENDER_FAILED",
          "Encoder crash",
          "encoding",
        ),
      );

      const err = (await transport
        .get("/renders/run-1")
        .catch((e: unknown) => e)) as ApiTransportError;
      expect(err.stage?.value).toBe("encoding");
    });
  });

  describe("network failures", () => {
    it("throws NetworkConnectionError on fetch rejection", async () => {
      fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as NetworkConnectionError;
      expect(err).toBeInstanceOf(NetworkConnectionError);
      expect(err.retryable.value).toBe(true);
      expect(err.message).toBe("Failed to fetch");
    });
  });

  describe("timeout abort", () => {
    it("throws NetworkConnectionError on AbortError", async () => {
      const abortErr = new DOMException(
        "The operation was aborted",
        "AbortError",
      );
      fetchMock.mockRejectedValueOnce(abortErr);

      const err = (await transport
        .get("/health")
        .catch((e: unknown) => e)) as NetworkConnectionError;
      expect(err).toBeInstanceOf(NetworkConnectionError);
      expect(err.message).toBe("Request timed out");
      expect(err.retryable.value).toBe(true);
    });
  });

  describe("signal composition", () => {
    it("passes an AbortSignal to fetch", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse({ status: "ok" }));

      await transport.get("/health");

      const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      expect(init.signal).toBeDefined();
    });
  });

  describe("auth / CSRF headers", () => {
    afterEach(() => {
      delete process.env.PSD_API_AUTH_TOKEN;
      delete process.env.PSD_API_CSRF_TOKEN;
    });

    it("omits auth headers when no token is configured", async () => {
      delete process.env.PSD_API_AUTH_TOKEN;
      delete process.env.PSD_API_CSRF_TOKEN;
      fetchMock.mockResolvedValueOnce(jsonResponse({ status: "ok" }));

      await transport.get("/health");

      const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      expect(init.headers).toEqual({
        "Content-Type": "application/json",
        Accept: "application/json",
      });
    });

    it("sends bearer and CSRF headers when configured", async () => {
      process.env.PSD_API_AUTH_TOKEN = "secret-token";
      process.env.PSD_API_CSRF_TOKEN = "csrf-token";
      fetchMock.mockResolvedValueOnce(jsonResponse({ status: "ok" }));

      await transport.post("/inspect", { input_path: "/x.psd" });

      const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      const headers = init.headers as Record<string, string>;
      expect(headers.Authorization).toBe("Bearer secret-token");
      expect(headers["X-CSRF-Token"]).toBe("csrf-token");
    });
  });
});
