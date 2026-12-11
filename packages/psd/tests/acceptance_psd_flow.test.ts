/**
 * Acceptance test for the psd feature: validate and parse an uploaded
 * PSD through the aggregate facade.
 *
 * AES103 prefix: acceptance_
 */

import { describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";
import { buildSyntheticPsd } from "./fixture_synthetic_psd.js";

/**
 * Build a structurally valid minimal PSD with the given layer count.
 *
 * The signed int16 count sits at offset + 4 of the Layer and Mask
 * Information section (after the 4-byte nested layer-info length prefix),
 * matching the PSD spec and parsePsdLayerCount().
 */
function makeValidPsdFile(layerCount: number): File {
  const layers = Array.from({ length: layerCount }, (_, i) => ({
    name: `Layer ${i + 1}`,
  }));
  const bytes = buildSyntheticPsd(layers, 100, 50);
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

    const validation = await aggregate.execute({
      operation: "validate",
      file: makeValidPsdFile(3),
    });
    expect(validation.validation?.valid).toBe(true);
    expect(validation.validation?.layerCount).toBe(3);

    const parsed = await aggregate.execute({
      operation: "parse",
      file: makeValidPsdFile(3),
    });
    expect(parsed.operation).toBe("parse");
    expect(parsed.document?.layerCount).toBe(3);
    expect(parsed.document?.layers).toHaveLength(3);
  });
});
