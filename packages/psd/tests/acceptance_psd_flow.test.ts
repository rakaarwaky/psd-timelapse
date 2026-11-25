/**
 * Acceptance test for the psd feature: validate and parse an uploaded
 * PSD through the aggregate facade.
 *
 * AES103 prefix: acceptance_
 */

import { describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";

const MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]); // "8BPS"

/** Build a structurally valid minimal PSD with the given layer count. */
function makeValidPsdFile(layerCount: number): File {
  const bytes = new Uint8Array(26 + 4 + 4 + 4 + 2);
  bytes.set(MAGIC, 0);
  bytes[5] = 0x01; // version 1 = PSD
  bytes[37] = 0x02; // layer and mask info length = 2
  bytes[38] = (layerCount >>> 8) & 0xff;
  bytes[39] = layerCount & 0xff;
  const file = new File([bytes as unknown as BlobPart], "design.psd", {
    type: "image/vnd.adobe.photoshop",
  });
  Object.defineProperty(file, "arrayBuffer", {
    value: async () => Promise.resolve(bytes.slice()),
    configurable: true,
  });
  return file;
}

describe("PSD acceptance flow", () => {
  it("validates and parses an uploaded PSD", async () => {
    const aggregate = createPsdAggregate();

    const validation = await aggregate.execute({ operation: "validate", file: makeValidPsdFile(3) });
    expect(validation.validation?.valid).toBe(true);
    expect(validation.validation?.layerCount).toBe(3);

    const parsed = await aggregate.execute({ operation: "parse", file: makeValidPsdFile(3) });
    expect(parsed.operation).toBe("parse");
    expect(parsed.document?.layerCount).toBe(3);
    expect(parsed.document?.layers).toHaveLength(3);
  });
});