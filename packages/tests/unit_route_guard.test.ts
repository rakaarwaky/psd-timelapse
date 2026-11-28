/**
 * Unit tests for the root resolveRootComponent route guard.
 *
 * Asserts that Queue/Studio/Gallery redirect to Home when no session token
 * is stored, while Home stays open to all. Also asserts the login helper
 * POSTs credentials and stores the returned bearer token in sessionStorage.
 */

import { describe, expect, it, vi } from "vitest";

import {
  clearSessionToken,
  getSessionToken,
  hasSessionToken,
  setSessionToken,
} from "../shared/src/common/utility_auth_session";
import { resolveRootComponent } from "../root_web_main_entry";

// Route guard requires a real window.location.hash. jsdom gives us both.
function setHash(hash: string): void {
  // resolveRootComponent strips the leading "#" and prepends "/", so set the
  // fragment without a leading slash (e.g. "#queue" -> rawHash "queue" -> "/queue").
  window.location.hash = `#${hash.replace(/^\//, "")}`;
}

describe("route guard in resolveRootComponent", () => {
  const clearToken = () => {
    clearSessionToken();
  };

  afterEach(() => {
    clearToken();
  });

  it("renders HomeRoot for /queue when no session token", () => {
    clearToken();
    setHash("queue");
    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
  });

  it("renders HomeRoot for /gallery when no session token", () => {
    clearToken();
    setHash("gallery");
    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
  });

  it("renders HomeRoot for /studio when no session token", () => {
    clearToken();
    setHash("studio");
    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
  });

  it("renders HomeRoot for the home path regardless of token", () => {
    clearToken();
    setHash("");
    expect(resolveRootComponent().name).toBe("HomeRoot");

    // Home stays open even when a token exists.
    setSessionToken("tok");
    expect(resolveRootComponent().name).toBe("HomeRoot");
  });

  it("renders QueueRoot for /queue when a session token exists", () => {
    setSessionToken("tok");
    setHash("queue");
    expect(resolveRootComponent().name).toBe("QueueRoot");
  });

  it("renders GalleryRoot for /gallery when a session token exists", () => {
    setSessionToken("tok");
    setHash("gallery");
    expect(resolveRootComponent().name).toBe("GalleryRoot");
  });

  it("renders StudioRoot for /studio when a session token exists", () => {
    setSessionToken("tok");
    setHash("studio");
    expect(resolveRootComponent().name).toBe("StudioRoot");
  });
});

describe("session token utility", () => {
  afterEach(() => {
    clearSessionToken();
  });

  it("starts empty and reports hasSessionToken=false", () => {
    expect(getSessionToken()).toBeNull();
    expect(hasSessionToken()).toBe(false);
  });

  it("stores and reports hasSessionToken=true", () => {
    setSessionToken("abc");
    expect(getSessionToken()).toBe("abc");
    expect(hasSessionToken()).toBe(true);
  });
});

describe("login helper", () => {
  afterEach(() => {
    clearSessionToken();
    vi.restoreAllMocks();
  });

  it("POSTs credentials and stores the returned token", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ token: "new-token", token_type: "bearer" }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const { login } = await import("../root_web_container_entry");
    await login("admin", "s3cret");

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: "admin", password: "s3cret" }),
      }),
    );
    expect(getSessionToken()).toBe("new-token");
  });

  it("throws on non-2xx and leaves the token unset", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({
        error: { code: "REQUEST_INVALID", message: "Invalid username or password" },
      }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const { login } = await import("../root_web_container_entry");
    await expect(login("admin", "wrong")).rejects.toThrow(
      /invalid username or password/i,
    );
    expect(getSessionToken()).toBeNull();
  });
});
