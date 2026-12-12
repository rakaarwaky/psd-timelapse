/**
 * Stateless URL helpers for the PSD Timelapse client transport layer.
 *
 * Pure functions that build endpoint URLs from route templates and
 * parameters. No state, no side-effects (AES404).
 */

/**
 * Replace `:param` placeholders in a route template with values.
 * Values are URL-encoded. Placeholders without a matching param are left unchanged.
 */
export function formatRoute(
  template: string,
  params: Record<string, string>,
): string {
  let result = template;
  for (const [key, value] of Object.entries(params)) {
    result = result.replaceAll(`:${key}`, encodeURIComponent(value));
  }
  return result;
}

/**
 * Build a full API URL by joining a base URL and a resolved route template.
 * Composes `baseUrl + formatRoute(endpointTemplate, params)`.
 */
export function buildApiUrl(
  baseUrl: string,
  endpointTemplate: string,
  params?: Record<string, string>,
): string {
  const resolved = params
    ? formatRoute(endpointTemplate, params)
    : endpointTemplate;
  const base = baseUrl.endsWith("/") ? baseUrl.slice(0, -1) : baseUrl;
  if (!resolved) {
    return base;
  }
  const path = resolved.startsWith("/") ? resolved : `/${resolved}`;
  return `${base}${path}`;
}

/**
 * Append URL-encoded query parameters to a fully-built URL string.
 * Undefined values are dropped.
 */
export function appendQueryParams(
  url: string,
  query: Record<string, string | number | boolean | undefined>,
): string {
  const searchParams = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined) {
      searchParams.append(key, String(value));
    }
  }
  const qs = searchParams.toString();
  if (!qs) return url;
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}${qs}`;
}
