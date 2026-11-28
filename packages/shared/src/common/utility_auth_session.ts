/**
 * Session-backed auth token utility for the PSD Timelapse web UI.
 *
 * The bearer token issued by ``POST /api/auth/login`` lives in
 * ``sessionStorage`` so it survives a page reload but not a tab close. Every
 * mutating transport call reads it at request time (see
 * ``ClientTransport.request``). Stateless — no React, no network.
 */

//: Key under which the bearer token is stored in sessionStorage.
export const AUTH_TOKEN_KEY = "pt_auth_token";

/** Return the stored bearer token, or null when none is stored. */
export function getSessionToken(): string | null {
  if (typeof sessionStorage === "undefined") return null;
  return sessionStorage.getItem(AUTH_TOKEN_KEY);
}

/** Persist the bearer token in sessionStorage. */
export function setSessionToken(token: string): void {
  if (typeof sessionStorage === "undefined") return;
  sessionStorage.setItem(AUTH_TOKEN_KEY, token);
}

/** Remove the bearer token from sessionStorage (logout). */
export function clearSessionToken(): void {
  if (typeof sessionStorage === "undefined") return;
  sessionStorage.removeItem(AUTH_TOKEN_KEY);
}

/** Return true when a bearer token is stored (user is logged in). */
export function hasSessionToken(): boolean {
  return getSessionToken() !== null;
}
