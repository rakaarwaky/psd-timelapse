/**
 * Smart router surface (role: router, AES201 row 12).
 *
 * Exports HOME_ROUTES — a static path table of routes the home
 * branch owns. Root renders HomeRoot directly behind these paths; the
 * path table is read by root_web_main_entry.ts to decide HomeRoot vs
 * DashboardRoot. Imports nothing from surfaces (AES201 row 12 compliant).
 */

export const HOME_ROUTES: string[] = ["/", "/showcase"];
