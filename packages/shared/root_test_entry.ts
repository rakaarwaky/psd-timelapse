import "@testing-library/jest-dom/vitest";

/**
 * Test setup surface (AES surface layer).
 *
 * Extends Vitest matchers with jest-dom assertions so every package test
 * can use `toBeInTheDocument()`, `toHaveTextContent()`, etc. Declares the
 * IS_REACT_ACT_ENVIRONMENT global so React act() flushes are deterministic.
 * No component logic — pure test infrastructure.
 */
declare global {
  var IS_REACT_ACT_ENVIRONMENT: boolean;
}

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

export {};
