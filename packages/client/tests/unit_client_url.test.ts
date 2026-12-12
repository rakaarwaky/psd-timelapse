/**
 * Unit tests for client URL utilities: buildApiUrl, formatRoute, appendQueryParams.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import {
  appendQueryParams,
  buildApiUrl,
  formatRoute,
} from "../../shared/src/client/utility_client_url.js";

describe("buildApiUrl", () => {
  const base = "http://127.0.0.1:8000/api";

  it("composes base URL and template with parameters", () => {
    const url = buildApiUrl(base, "/renders/:run_id", { run_id: "run-456" });
    expect(url).toBe("http://127.0.0.1:8000/api/renders/run-456");
  });

  it("handles base URL with trailing slash", () => {
    const url = buildApiUrl("http://127.0.0.1:8000/api/", "/health");
    expect(url).toBe("http://127.0.0.1:8000/api/health");
  });

  it("handles template without leading slash", () => {
    const url = buildApiUrl(base, "health");
    expect(url).toBe("http://127.0.0.1:8000/api/health");
  });

  it("handles empty route template", () => {
    expect(buildApiUrl(base, "")).toBe("http://127.0.0.1:8000/api");
    expect(buildApiUrl("http://127.0.0.1:8000/api/", "")).toBe(
      "http://127.0.0.1:8000/api",
    );
  });

  it("appends static template verbatim when no params are passed", () => {
    expect(buildApiUrl(base, "/config")).toBe(
      "http://127.0.0.1:8000/api/config",
    );
  });
});

describe("formatRoute", () => {
  it("substitutes route placeholder with value", () => {
    const result = formatRoute("/renders/:run_id/progress", {
      run_id: "abc-123",
    });
    expect(result).toBe("/renders/abc-123/progress");
  });

  it("encodes replacement values using encodeURIComponent", () => {
    const result = formatRoute("/files/:path", {
      path: "folder/name with spaces",
    });
    expect(result).toBe("/files/folder%2Fname%20with%20spaces");
  });

  it("replaces duplicate placeholders", () => {
    const result = formatRoute("/cluster/:id/node/:id", { id: "node-1" });
    expect(result).toBe("/cluster/node-1/node/node-1");
  });

  it("leaves unmapped placeholders unchanged", () => {
    const result = formatRoute("/renders/:run_id/:action", { run_id: "run-1" });
    expect(result).toBe("/renders/run-1/:action");
  });
});

describe("appendQueryParams", () => {
  const base = "http://127.0.0.1:8000/api/renders";

  it("appends query parameters with ? separator", () => {
    const result = appendQueryParams(base, { limit: 10, active: true });
    expect(result).toBe(
      "http://127.0.0.1:8000/api/renders?limit=10&active=true",
    );
  });

  it("appends query parameters with & when URL already contains query string", () => {
    const result = appendQueryParams(
      "http://127.0.0.1:8000/api/renders?sort=desc",
      {
        limit: 5,
      },
    );
    expect(result).toBe("http://127.0.0.1:8000/api/renders?sort=desc&limit=5");
  });

  it("returns original URL when params dictionary is empty", () => {
    expect(appendQueryParams(base, {})).toBe(base);
  });

  it("drops undefined values from query string", () => {
    const result = appendQueryParams(base, {
      limit: 20,
      filter: undefined,
      cursor: "abc",
    });
    expect(result).toBe(
      "http://127.0.0.1:8000/api/renders?limit=20&cursor=abc",
    );
  });

  it("encodes special characters in query keys and values", () => {
    const result = appendQueryParams(base, {
      "tag name": "music & arts",
    });
    expect(result).toBe(
      "http://127.0.0.1:8000/api/renders?tag+name=music+%26+arts",
    );
  });
});
