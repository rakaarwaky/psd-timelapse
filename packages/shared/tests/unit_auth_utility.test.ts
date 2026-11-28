/**
 * Unit tests for the session-backed auth token utility.
 */

import { describe, expect, it } from "vitest";

import {
  AUTH_TOKEN_KEY,
  clearSessionToken,
  getSessionToken,
  hasSessionToken,
  setSessionToken,
} from "../src/common/utility_auth_session";

describe("session-backed auth token utility", () => {
  afterEach(() => {
    sessionStorage.clear();
  });

  it("getSessionToken returns null when nothing stored", () => {
    expect(getSessionToken()).toBeNull();
  });

  it("setSessionToken / getSessionToken round-trip", () => {
    setSessionToken("abc123");
    expect(getSessionToken()).toBe("abc123");
  });

  it("hasSessionToken reflects presence of a token", () => {
    expect(hasSessionToken()).toBe(false);
    setSessionToken("tok");
    expect(hasSessionToken()).toBe(true);
    clearSessionToken();
    expect(hasSessionToken()).toBe(false);
  });

  it("clearSessionToken removes the token", () => {
    setSessionToken("tok");
    clearSessionToken();
    expect(getSessionToken()).toBeNull();
  });

  it("uses the documented storage key", () => {
    setSessionToken("tok");
    expect(sessionStorage.getItem(AUTH_TOKEN_KEY)).toBe("tok");
  });
});
