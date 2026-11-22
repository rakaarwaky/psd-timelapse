/**
 * E2E tests for the psd feature: full request lifecycle
 * (file pick → parse → validate → edit → render dispatch).
 *
 * AES103 prefix: e2e_
 */

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";
import type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";

/** Build a File whose arrayBuffer returns the given bytes (jsdom-safe). */
function makeFile(name: string, bytes: Uint8Array): File {
  const file = new File([bytes as unknown as BlobPart], name, {
    type: "image/vnd.adobe.photoshop",
  });
  Object.defineProperty(file, "arrayBuffer", {
    value: async () => Promise.resolve(bytes.slice()),
    configurable: true,
  });
  return file;
}

describe("Psd e2e: full request lifecycle", () => {
  let aggregate: IPsdAggregate;

  beforeAll(() => {
    aggregate = createPsdAggregate();
  });

  beforeEach(() => {
    // stateless aggregate; nothing to reset
  });

  afterAll(() => {
    // no teardown needed
  });

  it("completes validate → rearrange → remove lifecycle", async () => {
    const file = makeFile(
      "design.psd",
      new Uint8Array([
        0x38, 0x42, 0x50, 0x53, // "8BPS"
        0x00, 0x01,             // version 1
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, // reserved
        0x00, 0x01,             // 1 channel
        0x00, 0x00, 0x00, 0x01, // height 1
        0x00, 0x00, 0x00, 0x01, // width 1
        0x00, 0x08,             // depth 8
        0x00, 0x00,             // color mode 0
        0x00, 0x00, 0x00, 0x00, // color mode data length 0
        0x00, 0x00, 0x00, 0x00, // image resources length 0
        0x00, 0x00, 0x00, 0x02, // layer info length 2
        0x00, 0x03,             // layer count 3
      ]),
      "design.psd",
      { type: "image/vnd.adobe.photoshop" },
    );
    const validation = await aggregate.execute({ operation: "validate", file });
    expect(validation.operation).toBe("validate");
    expect(validation.validation?.valid).toBe(true);

    const doc = {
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

    const removed = await aggregate.execute({
      operation: "remove_layer",
      document: rearranged.document!,
      layerId: "layer-2",
    });
    expect(removed.document?.layerCount).toBe(2);
    expect(removed.document?.layers.map((l) => l.name)).toEqual(["B", "A"]);
  });
});