/**
 * Regression tests for root_web_smart_container smart containers after the
 * client aggregate refactor to a single `execute(...)` dispatch entry point.
 *
 * Covers: QueueContainer calls `execute({ operation: "list_completed_runs" })`
 * instead of the removed `client.listCompletedRuns()` (fixes white screen).
 * AES103 prefix: unit_
 */

import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import type { ReactElement } from "react";

import { ClientProvider } from "../../shell/src/surface_client_hook";
import { QueueContainer } from "../../root_web_queue_container";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate";

function renderWithClient(ui: ReactElement, client: IClientAggregate | null) {
  if (client === null) return render(ui);
  return render(<ClientProvider client={client}>{ui}</ClientProvider>);
}

function makeClient(overrides: Partial<IClientAggregate> = {}): IClientAggregate {
  return {
    execute: vi.fn(async (input: { operation: string }) => {
      if (input.operation === "list_completed_runs") {
        return { operation: "list_completed_runs", completedRuns: [] };
      }
      return { operation: input.operation };
    }),
    ...overrides,
  } as unknown as IClientAggregate;
}

describe("QueueContainer — client aggregate dispatch", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("calls execute('list_completed_runs'), not client.listCompletedRuns", async () => {
    const client = makeClient() as IClientAggregate;
    const execSpy = vi.spyOn(client, "execute");
    renderWithClient(<QueueContainer />, client);

    await waitFor(() => {
      expect(execSpy).toHaveBeenCalledWith(
        expect.objectContaining({ operation: "list_completed_runs" }),
      );
    });

    // The removed direct method must NOT be invoked.
    expect((client as any).listCompletedRuns).not.toBeDefined();
  });
});
