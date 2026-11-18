/**
 * Unit tests for shell/surface_client_hook — ClientProvider, useOptionalClient,
 * and useRenderProgress idle-state path.
 *
 * All 3 symbols are exercised. The live subscription path (watchProgress) is
 * covered by integration_client_flow.test.ts; this file verifies the hook's
 * local state contract in isolation.
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { createElement } from "react";
import { render, screen } from "@testing-library/react";
import {
  ClientProvider,
  useOptionalClient,
  useRenderProgress,
} from "../src/surface_client_hook";
import type { IClientAggregate } from "../../client/src/index";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Minimal renderer that exercises the hook under a ClientProvider. */
function Harness({ children }: { children: React.ReactNode }) {
  return createElement(ClientProvider, { client: mockClient, children });
}

const mockClient = vi.mocked({
  inspect: vi.fn(),
  inspectFull: vi.fn(),
  startRender: vi.fn(),
  downloadOutput: vi.fn(),
  listCompletedRuns: vi.fn(),
  checkProgress: vi.fn(),
  fetchResult: vi.fn(),
  cancel: vi.fn(),
  retry: vi.fn(),
  watchProgress: vi.fn(() => () => undefined),
  probeHealth: vi.fn(),
  loadConfig: vi.fn(),
} as unknown as IClientAggregate);

function consumeOptional() {
  // render a tiny component that calls useOptionalClient so we can assert
  function Reader() {
    const c = useOptionalClient();
    return createElement("span", { "data-testid": "reader" }, c ? "has-client" : "no-client");
  }
  return Reader;
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("surface_client_hook", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("useOptionalClient returns the aggregate inside a ClientProvider", () => {
    const Reader = consumeOptional();
    render(createElement(Harness, null, createElement(Reader)));
    expect(screen.getByTestId("reader").textContent).toBe("has-client");
  });

  it("useOptionalClient returns null outside a ClientProvider", () => {
    const Reader = consumeOptional();
    render(createElement(Reader));
    expect(screen.getByTestId("reader").textContent).toBe("no-client");
  });

  it("useRenderProgress returns idle state when runId is null", () => {
    // Render a component that calls useRenderProgress(null) and surfaces its state
    function ProgressReader() {
      const s = useRenderProgress(null);
      return createElement("span", null, `status=${s.status}`);
    }
    render(createElement(Harness, null, createElement(ProgressReader)));
    expect(screen.getByText(/status=idle/)).toBeInTheDocument();
    expect(mockClient.watchProgress).not.toHaveBeenCalled();
  });

  it("useRenderProgress does not subscribe when aggregate is absent", () => {
    function ProgressReader() {
      const s = useRenderProgress("some-run-id");
      return createElement("span", null, `status=${s.status}`);
    }
    // No ClientProvider wraps this
    render(createElement(ProgressReader));
    expect(screen.getByText(/status=idle/)).toBeInTheDocument();
    expect(mockClient.watchProgress).not.toHaveBeenCalled();
  });
});
