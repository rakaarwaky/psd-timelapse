import { expect, describe, it } from "vitest";
import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, vi } from "vitest";

/**
 * Test setup entry (AES root layer).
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

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

export { expect, describe, it };
