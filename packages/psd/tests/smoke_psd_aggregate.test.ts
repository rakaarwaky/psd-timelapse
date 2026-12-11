/**
 * Smoke tests for the psd feature: aggregate boots and responds.
 *
 * The package does no transport; this proves the aggregate boots and
 * responds to a validate operation.
 *
 * AES103 prefix: smoke_
 */

import { describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";

function makePsdFile(name: string): File {
  const file = new File([new Uint8Array([0x38, 0x42, 0x50, 0x53])], name, {
    type: "image/vnd.adobe.photoshop",
  });
  Object.defineProperty(file, "arrayBuffer", {
    value: async () =>
      Promise.resolve(new Uint8Array([0x38, 0x42, 0x50, 0x53]).buffer),
    configurable: true,
  });
  return file;
}

describe("Psd aggregate smoke", () => {
  it("boots the aggregate without errors", () => {
    const aggregate = createPsdAggregate();
    expect(aggregate).toBeDefined();
    expect(typeof aggregate.execute).toBe("function");
  });

  it("responds to a validate operation", async () => {
    const aggregate = createPsdAggregate();
    const file = makePsdFile("test.psd");
    const out = await aggregate.execute({ operation: "validate", file });
    expect(out.operation).toBe("validate");
    expect(out.validation).toBeDefined();
  });
});
