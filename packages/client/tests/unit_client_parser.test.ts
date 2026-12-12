/**
 * Unit tests for client parser utilities: parseSseChunk, parseJsonSafely, normalizeErrorEnvelope.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import {
  normalizeErrorEnvelope,
  parseJsonSafely,
  parseSseChunk,
} from "../../shared/src/client/utility_client_parser.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";

describe("parseSseChunk", () => {
  it("parses single data line chunk", () => {
    const chunk = "data: hello world\n\n";
    const result = parseSseChunk(chunk);
    expect(result).toEqual([{ data: "hello world" }]);
  });

  it("parses event, id, and data fields", () => {
    const chunk = 'event: progress\nid: evt-123\ndata: {"percent":50}\n\n';
    const result = parseSseChunk(chunk);
    expect(result).toEqual([
      {
        event: "progress",
        id: "evt-123",
        data: '{"percent":50}',
      },
    ]);
  });

  it("concatenates consecutive data: lines with newline separator", () => {
    const chunk = "data: first line\ndata: second line\ndata: third line\n\n";
    const result = parseSseChunk(chunk);
    expect(result).toEqual([
      {
        data: "first line\nsecond line\nthird line",
      },
    ]);
  });

  it("parses multiple frames separated by blank lines", () => {
    const chunk = "data: msg1\n\nevent: done\ndata: msg2\n\n";
    const result = parseSseChunk(chunk);
    expect(result).toHaveLength(2);
    expect(result[0]).toEqual({ data: "msg1" });
    expect(result[1]).toEqual({ event: "done", data: "msg2" });
  });

  it("ignores SSE comment lines starting with colon", () => {
    const chunk = ": heartbeat comment\ndata: actual payload\n\n";
    const result = parseSseChunk(chunk);
    expect(result).toEqual([{ data: "actual payload" }]);
  });

  it("returns empty array when chunk only contains comments", () => {
    const chunk = ": ping\n: keepalive\n\n";
    const result = parseSseChunk(chunk);
    expect(result).toEqual([]);
  });

  it("ignores retry directive lines", () => {
    const chunk = "retry: 2500\ndata: event after retry\n\n";
    const result = parseSseChunk(chunk);
    expect(result).toEqual([{ data: "event after retry" }]);
  });

  it("handles empty and whitespace-only chunks gracefully", () => {
    expect(parseSseChunk("")).toEqual([]);
    expect(parseSseChunk("   \n\n  \n")).toEqual([]);
  });

  it("handles malformed chunk lines without data lines", () => {
    const chunk = "random text without sse fields\nfoo bar\n\n";
    expect(parseSseChunk(chunk)).toEqual([]);
  });
});

describe("parseJsonSafely", () => {
  it("parses valid JSON object", () => {
    const result = parseJsonSafely<{ name: string }>('{"name":"psd"}');
    expect(result).toEqual({ name: "psd" });
  });

  it("parses valid JSON array", () => {
    const result = parseJsonSafely<number[]>("[1, 2, 3]");
    expect(result).toEqual([1, 2, 3]);
  });

  it("parses valid JSON primitives", () => {
    expect(parseJsonSafely<number>("42")).toBe(42);
    expect(parseJsonSafely<boolean>("true")).toBe(true);
    expect(parseJsonSafely<boolean>("false")).toBe(false);
    expect(parseJsonSafely<string>('"hello"')).toBe("hello");
    expect(parseJsonSafely("null")).toBeNull();
  });

  it("returns fallback on invalid or truncated JSON syntax", () => {
    expect(parseJsonSafely('{"truncated":', { fallback: true })).toEqual({
      fallback: true,
    });
    expect(parseJsonSafely("{invalid: json}", null)).toBeNull();
    expect(parseJsonSafely("", "default")).toBe("default");
  });

  it("returns null when no fallback is provided on error", () => {
    expect(parseJsonSafely("not valid json")).toBeNull();
  });
});

describe("normalizeErrorEnvelope", () => {
  it("unwraps valid error envelope with code, message, and stage", () => {
    const body = {
      error: {
        code: "VALIDATION_FAILED",
        message: "Invalid PSD dimensions",
        stage: "validating",
      },
    };
    const err = normalizeErrorEnvelope(400, body);
    expect(err).toBeInstanceOf(ApiTransportError);
    expect(err.code?.value).toBe("VALIDATION_FAILED");
    expect(err.message).toBe("Invalid PSD dimensions");
    expect(err.stage?.value).toBe("validating");
    expect(err.status?.value).toBe(400);
    expect(err.retryable.value).toBe(false);
  });

  it("handles 5xx status codes with retryable=true", () => {
    const body = {
      error: {
        code: "INTERNAL_ERROR",
        message: "Renderer crashed",
      },
    };
    const err500 = normalizeErrorEnvelope(500, body);
    expect(err500.retryable.value).toBe(true);
    expect(err500.status?.value).toBe(500);

    const err503 = normalizeErrorEnvelope(503, body);
    expect(err503.retryable.value).toBe(true);
  });

  it("maps retryable statuses 408, 425, and 429 to retryable=true", () => {
    const err408 = normalizeErrorEnvelope(408, {
      error: { code: "TIMEOUT", message: "Timeout" },
    });
    expect(err408.retryable.value).toBe(true);

    const err425 = normalizeErrorEnvelope(425, {
      error: { code: "TOO_EARLY", message: "Too early" },
    });
    expect(err425.retryable.value).toBe(true);

    const err429 = normalizeErrorEnvelope(429, {
      error: { code: "RATE_LIMITED", message: "Slow down" },
    });
    expect(err429.retryable.value).toBe(true);
  });

  it("maps standard 4xx statuses 400, 404, 422 to retryable=false", () => {
    expect(normalizeErrorEnvelope(400, {}).retryable.value).toBe(false);
    expect(normalizeErrorEnvelope(404, {}).retryable.value).toBe(false);
    expect(normalizeErrorEnvelope(422, {}).retryable.value).toBe(false);
  });

  it("maps 409 to retryable only when code is ACTIVE_JOB_CONFLICT", () => {
    const conflictActive = normalizeErrorEnvelope(409, {
      error: { code: "ACTIVE_JOB_CONFLICT", message: "Another job is active" },
    });
    expect(conflictActive.retryable.value).toBe(true);

    const conflictOther = normalizeErrorEnvelope(409, {
      error: { code: "FILE_EXISTS_CONFLICT", message: "File already exists" },
    });
    expect(conflictOther.retryable.value).toBe(false);
  });

  it("handles missing fields in error object gracefully", () => {
    const err = normalizeErrorEnvelope(404, { error: {} });
    expect(err).toBeInstanceOf(ApiTransportError);
    expect(err.code?.value).toBe("HTTP_404");
    expect(err.message).toBe("Request failed with status 404");
    expect(err.stage).toBeUndefined();
    expect(err.retryable.value).toBe(false);
  });

  it("handles non-object response bodies gracefully", () => {
    const errNull = normalizeErrorEnvelope(502, null);
    expect(errNull.code?.value).toBe("HTTP_502");
    expect(errNull.status?.value).toBe(502);
    expect(errNull.retryable.value).toBe(true);

    const errStr = normalizeErrorEnvelope(504, "Gateway Timeout");
    expect(errStr.code?.value).toBe("HTTP_504");
    expect(errStr.status?.value).toBe(504);
    expect(errStr.retryable.value).toBe(true);
  });
});
