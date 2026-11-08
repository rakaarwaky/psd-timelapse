/**
 * Smart router surface (role: router, AES201 row 12).
 *
 * Exports HOMEPAGE_ROUTES — a static path table of routes the homepage
 * branch owns. Root renders HomepageRoot directly behind these paths; the
 * path table is read by root_web_main_entry.ts to decide HomepageRoot vs
 * DashboardRoot. Imports nothing from surfaces (AES201 row 12 compliant).
 */

export const HOMEPAGE_ROUTES: string[] = ["/", "/studio", "/showcase"];
