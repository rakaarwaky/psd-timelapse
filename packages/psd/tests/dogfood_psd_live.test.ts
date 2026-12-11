/**
 * Dogfood tests for the psd feature: CLI against live service/session.
 * Skips when the live service is unavailable.
 *
 * AES103 prefix: dogfood_
 */

import { beforeAll, describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";

const LIVE_SERVICE = typeof process.env.PSD_LIVE_SERVICE !== "undefined";

describe("Psd dogfood (skipped when no live service)", () => {
  beforeAll(() => {
    if (!LIVE_SERVICE) {
      return;
    }
  });

  it("exercises validate against a live session when available", async () => {
    if (!LIVE_SERVICE) {
      return;
    }
    const aggregate = createPsdAggregate();
    const file = new File(
      [new Uint8Array([0x38, 0x42, 0x50, 0x53])],
      "live.psd",
      {
        type: "image/vnd.adobe.photoshop",
      },
    );
    const out = await aggregate.execute({ operation: "validate", file });
    expect(out.operation).toBe("validate");
  });
});
