import { afterEach, expect, vi } from "vitest";
import { cleanup } from "@testing-library/react";
import * as jestDomMatchers from "@testing-library/jest-dom/matchers";

// Register jest-dom matchers (toBeInTheDocument, toHaveTextContent, …) on
// vitest's expect. Named import keeps AES203 satisfied (binding is used here).
expect.extend(jestDomMatchers);

declare global {
  var IS_REACT_ACT_ENVIRONMENT: boolean;
}

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});
