/**
 * Integration tests for the psd feature: parse → validate → edit → preview
 * flows using the aggregate facade.
 *
 * AES103 prefix: integration_
 */

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";
import type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";
import type { PsdDocumentVO } from "../../shared/src/psd/taxonomy_psd_vo.js";

function makePsdFile(name: string, magic: boolean = true): File {
  const bytes = magic ? new Uint8Array([0x38, 0x42, 0x50, 0x53]) : new Uint8Array([0, 0, 0, 0]);
  const file = new File([bytes], name, { type: "image/vnd.adobe.photoshop" });
  Object.defineProperty(file, "arrayBuffer", {
    value: async () => Promise.resolve(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength)),
    configurable: true,
  });
  return file;
}

describe("Psd integration: parse → validate → edit → preview", () => {
  let aggregate: IPsdAggregate;

  beforeAll(() => {
    aggregate = createPsdAggregate();
  });

  beforeEach(() => {
    // fresh aggregate each test; no state to reset (stateless)
  });

  afterAll(() => {
    // no teardown needed (no transport, no server)
  });

  it("boots the aggregate and responds to validate with a File", async () => {
    const file = makePsdFile("design.psd");
    const out = await aggregate.execute({ operation: "validate", file });
    expect(out.operation).toBe("validate");
    expect(out.validation?.valid).toBe(true);
  });

  it("rejects a non-.psd file through the aggregate", async () => {
    const file = makePsdFile("photo.png");
    await expect(aggregate.execute({ operation: "validate", file })).rejects.toThrow();
  });

  it("applies rearrange → toggle → remove through the aggregate immutably", async () => {
    const doc: PsdDocumentVO = {
      width: 1920,
      height: 1080,
      layerCount: 3,
      layers: [
        { id: "layer-0", name: "A", visible: true, bounds: { x: 0, y: 0, width: 100, height: 100 } },
        { id: "layer-1", name: "B", visible: true, bounds: { x: 0, y: 0, width: 100, height: 100 } },
        { id: "layer-2", name: "C", visible: true, bounds: { x: 0, y: 0, width: 100, height: 100 } },
      ],
    };

    const rearranged = await aggregate.execute({
      operation: "rearrange_layers",
      document: doc,
      fromIndex: 0,
      toIndex: 2,
    });
    expect(rearranged.document?.layers.map((l) => l.name)).toEqual(["B", "C", "A"]);

    const hidden = await aggregate.execute({
      operation: "toggle_visibility",
      document: rearranged.document!,
      layerId: "layer-1",
      visible: false,
    });
    expect(hidden.document?.layers.find((l) => l.id === "layer-1")?.visible).toBe(false);

    const removed = await aggregate.execute({
      operation: "remove_layer",
      document: hidden.document!,
      layerId: "layer-2",
    });
    expect(removed.document?.layers.map((l) => l.name)).toEqual(["B", "A"]);
    expect(removed.document?.layerCount).toBe(2);

    // original doc unchanged throughout
    expect(doc.layers.map((l) => l.name)).toEqual(["A", "B", "C"]);
  });
});
