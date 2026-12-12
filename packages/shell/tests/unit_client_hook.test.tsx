/**
 * Unit tests for shell/surface_client_hook — ClientProvider, useOptionalClient,
 * and useRenderProgress idle-state path.
 *
 * All 3 symbols are exercised. The hook's subscription and cleanup lifecycle
 * are verified here; integration_client_flow.test.ts covers the live stream.
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { createElement } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import {
  ClientProvider,
  useOptionalClient,
  useRenderProgress,
} from "../src/surface_client_hook";
import type { IClientAggregate } from "../../client/src/index";
import type {
  ClientExecuteInput,
  ClientExecuteOutput,
} from "../../shared/src/client/taxonomy_client_vo";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Minimal renderer that exercises the hook under a ClientProvider. */
function Harness({ children }: { children: React.ReactNode }) {
  return createElement(ClientProvider, { client: mockClient, children });
}

const unsubscribe = vi.fn();
const mockClient = vi.mocked({
  execute: vi.fn(
    async (input: ClientExecuteInput): Promise<ClientExecuteOutput> => {
      if (input.operation === "watch_progress") {
        return { operation: "watch_progress", unsubscribe };
      }
      return { operation: input.operation };
    },
  ),
} as unknown as IClientAggregate);

function consumeOptional() {
  // render a tiny component that calls useOptionalClient so we can assert
  function Reader() {
    const c = useOptionalClient();
    return createElement(
      "span",
      { "data-testid": "reader" },
      c ? "has-client" : "no-client",
    );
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
    expect(mockClient.execute).not.toHaveBeenCalled();
  });

  it("useRenderProgress does not subscribe when aggregate is absent", () => {
    function ProgressReader() {
      const s = useRenderProgress("some-run-id");
      return createElement("span", null, `status=${s.status}`);
    }
    // No ClientProvider wraps this
    render(createElement(ProgressReader));
    expect(screen.getByText(/status=idle/)).toBeInTheDocument();
    expect(mockClient.execute).not.toHaveBeenCalled();
  });

  it("disposes a subscription that resolves after the hook unmounts", async () => {
    let resolveWatch!: (output: ClientExecuteOutput) => void;
    const pendingWatch = new Promise<ClientExecuteOutput>((resolve) => {
      resolveWatch = resolve;
    });
    mockClient.execute.mockImplementationOnce(() => pendingWatch);

    function ProgressReader() {
      const s = useRenderProgress("run-42");
      return createElement("span", null, `status=${s.status}`);
    }
    const { unmount } = render(
      createElement(Harness, null, createElement(ProgressReader)),
    );

    await waitFor(() => {
      expect(mockClient.execute).toHaveBeenCalledWith(
        expect.objectContaining({
          operation: "watch_progress",
          runId: { value: "run-42" },
        }),
      );
    });
    const signal = mockClient.execute.mock.calls[0]?.[0].signal;
    expect(signal).toBeInstanceOf(AbortSignal);

    unmount();
    expect(signal?.aborted).toBe(true);
    resolveWatch({ operation: "watch_progress", unsubscribe });
    await waitFor(() => expect(unsubscribe).toHaveBeenCalledOnce());
  });
});
