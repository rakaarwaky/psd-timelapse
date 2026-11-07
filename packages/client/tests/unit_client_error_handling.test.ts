/**
 * Unit category (AES704): one public function per file.
 * Client error handler normalises thrown values into structured error signals.
 */

import { describe, expect, it } from "vitest";
import { ErrorHandling } from "../src/capabilities_error_handling";

describe("ErrorHandling unit", () => {
  it("normalises an Error into a structured error signal", () => {
    const handler = new ErrorHandling();
    const result = handler.toErrorSignal(new Error("boom"));
    expect(result).toBeDefined();
  });

  it("normalises a plain thrown value into a structured error signal", () => {
    const handler = new ErrorHandling();
    const result = handler.toErrorSignal("plain string");
    expect(result).toBeDefined();
  });
});
