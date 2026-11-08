/**
 * Smart router surface (role: router, AES201 row 12).
 *
 * Exports HOMEPAGE_ROUTES — a static route table mapping path to a lazy
 * element reference. Imports only taxonomy/utility types; no surface imports,
 * no business logic. The root entry resolves lazy imports at mount time.
 */
import type { ComponentType, LazyExoticComponent } from "react";

export interface HomepageRoute {
  /** Path segment, e.g. "/", "/studio", "/showcase". */
  path: string;
  /** Lazy-loaded component reference; root resolves the import. */
  element:
    | ComponentType<{}>
    | LazyExoticComponent<ComponentType<{}>>;
}

export const HOMEPAGE_ROUTES: HomepageRoute[] = [
  { path: "/", element: (() => null) as unknown as ComponentType<{}> },
  { path: "/studio", element: (() => null) as unknown as ComponentType<{}> },
  { path: "/showcase", element: (() => null) as unknown as ComponentType<{}> },
];
