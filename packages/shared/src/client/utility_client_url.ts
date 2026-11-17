/**
 * Stateless URL helpers for the PSD Timelapse client transport layer.
 *
 * Pure functions that build endpoint URLs from route templates and
 * parameters. No state, no side-effects (AES404).
 */

import { API_BASE_URL_DEFAULT } from "./taxonomy_client_constant.js";

/**
 * Build a full API URL by joining a base and a resolved route.
 */
export function buildApiUrl(route: string, baseUrl: string = API_BASE_URL_DEFAULT): string {
  const base = baseUrl.endsWith("/") ? baseUrl.slice(0, -1) : baseUrl;
  const path = route.startsWith("/") ? route : `/${route}`;
  return `${base}${path}`;
}

/**
 * Replace `:param` placeholders in a route template with values.
 */
export function formatRoute(template: string, params: Record<string, string>): string {
  let result = template;
  for (const [key, value] of Object.entries(params)) {
    result = result.replace(`:${key}`, encodeURIComponent(value));
  }
  return result;
}

/**
 * Append query parameters to a URL string.
 */
export function appendQueryParams(url: string, params: Record<string, string>): string {
  const entries = Object.entries(params).filter(([, v]) => v !== "");
  if (entries.length === 0) return url;
  const qs = entries
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
    .join("&");
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}${qs}`;
}
