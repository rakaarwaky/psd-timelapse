/**
 * E2E tests for the psd feature: full request lifecycle
 * (file pick → parse → validate → edit → render dispatch).
 *
 * AES103 prefix: e2e_
 */

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";
import type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";
import { syntheticPsdFile } from "./fixture_synthetic_psd.js";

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
    const file = syntheticPsdFile(
      "design.psd",
      [{ name: "A" }, { name: "B" }, { name: "C" }],
      1,
      1,
    );
    const validation = await aggregate.execute({ operation: "validate", file });
    expect(validation.operation).toBe("validate");
    expect(validation.validation?.valid).toBe(true);

    const doc = {
      width: 1920,
      height: 1080,
      layerCount: 3,
      layers: [
        {
          id: "layer-0",
          name: "A",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
        {
          id: "layer-1",
          name: "B",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
        {
          id: "layer-2",
          name: "C",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
      ],
    };

    const rearranged = await aggregate.execute({
      operation: "rearrange_layers",
      document: doc,
      fromIndex: 0,
      toIndex: 2,
    });
    expect(rearranged.document?.layers.map((l) => l.name)).toEqual([
      "B",
      "C",
      "A",
    ]);

    const removed = await aggregate.execute({
      operation: "remove_layer",
      document: rearranged.document!,
      layerId: "layer-2",
    });
    expect(removed.document?.layerCount).toBe(2);
    expect(removed.document?.layers.map((l) => l.name)).toEqual(["B", "A"]);
  });
});
