/**
 * Unit tests for PsdValidate: file validation (extension + magic bytes +
 * Layer and Mask Information section) and document validation.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import { PsdValidate } from "../src/capabilities_psd_validate.js";
import type { PsdSecurityAuditEventVO } from "../../shared/src/psd/taxonomy_psd_vo.js";
import { PsdValidationError } from "../../shared/src/psd/taxonomy_psd_error.js";
import { buildSyntheticPsd } from "./fixture_synthetic_psd.js";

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

const MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]); // "8BPS"

/**
 * Build a structurally valid minimal PSD with `layerCount` real layer
 * records. The signed int16 layer count sits at offset + 4 of the Layer
 * and Mask Information section (immediately after the 4-byte layer-info
 * length prefix), matching the PSD spec and parsePsdLayerCount().
 */
function makeMinimalPsd(
  layerCount: number,
  width = 100,
  height = 50,
): Uint8Array {
  const layers = Array.from({ length: layerCount }, (_, i) => ({
    name: `Layer ${i + 1}`,
  }));
  return buildSyntheticPsd(layers, width, height);
}

describe("PsdValidate", () => {
  const validate = new PsdValidate();

  describe("validatePsdFile", () => {
    it("returns valid=true with the real layer count for a structurally valid .psd file", async () => {
      const result = await validate.validatePsdFile(
        makeFile("test.psd", makeMinimalPsd(3)),
      );
      expect(result.valid).toBe(true);
      expect(result.errors).toEqual([]);
      expect(result.layerCount).toBe(3);
      expect(result.summary).toMatchObject({ width: 100, height: 50 });
    });

    it("throws PsdValidationError INVALID_EXTENSION for a non-.psd file", async () => {
      await expect(
        validate.validatePsdFile(makeFile("test.png", MAGIC)),
      ).rejects.toMatchObject({ code: { value: "INVALID_EXTENSION" } });
    });

    it("throws PsdValidationError INVALID_FORMAT for bad magic bytes", async () => {
      await expect(
        validate.validatePsdFile(
          makeFile("test.psd", new Uint8Array([0, 0, 0, 0])),
        ),
      ).rejects.toMatchObject({ code: { value: "INVALID_FORMAT" } });
    });

    it("returns valid=true with layerCount 0 for a zero-length layer and mask info section", async () => {
      const bytes = makeMinimalPsd(3);
      // zero the layer and mask info length (bytes 34-37) → valid empty PSD
      bytes[34] = 0;
      bytes[35] = 0;
      bytes[36] = 0;
      bytes[37] = 0;
      const result = await validate.validatePsdFile(
        makeFile("empty.psd", bytes),
      );
      expect(result.valid).toBe(true);
      expect(result.errors).toEqual([]);
      expect(result.layerCount).toBe(0);
    });

    it("throws PsdValidationError TRUNCATED_LAYER_INFO when the section extends past EOF", async () => {
      const bytes = makeMinimalPsd(3);
      // claim a huge layer and mask info length (bytes 34-37)
      bytes[34] = 0x00;
      bytes[35] = 0x21;
      bytes[36] = 0xc5;
      bytes[37] = 0x62;
      await expect(
        validate.validatePsdFile(makeFile("corrupt.psd", bytes)),
      ).rejects.toMatchObject({ code: { value: "TRUNCATED_LAYER_INFO" } });
    });

    it("throws TRUNCATED_LAYER_INFO when the file is too short to contain the section lengths", async () => {
      // only the 26-byte header, no length fields after it
      await expect(
        validate.validatePsdFile(
          makeFile("short.psd", makeMinimalPsd(1).slice(0, 26)),
        ),
      ).rejects.toMatchObject({ code: { value: "TRUNCATED_LAYER_INFO" } });
    });

    it("throws PsdValidationError FILE_TOO_LARGE above MAX_PSD_FILE_SIZE_BYTES without reading the file", async () => {
      const big = makeFile("huge.psd", MAGIC);
      Object.defineProperty(big, "size", {
        value: 500_000_001,
        configurable: true,
      });
      let read = false;
      Object.defineProperty(big, "arrayBuffer", {
        value: async () => {
          read = true;
          return MAGIC.slice().buffer;
        },
        configurable: true,
      });
      await expect(validate.validatePsdFile(big)).rejects.toMatchObject({
        code: { value: "FILE_TOO_LARGE" },
      });
      expect(read).toBe(false);
    });

    it("includes file info in the summary", async () => {
      const result = await validate.validatePsdFile(
        makeFile("design.psd", makeMinimalPsd(2)),
      );
      expect(result.summary).toHaveProperty("name", "design.psd");
      expect(result.summary).toHaveProperty("sizeBytes");
      expect(result.summary).toHaveProperty("type");
    });
  });

  describe("security audit sink", () => {
    it("emits exactly one event per rejection without logging file contents", async () => {
      const events: PsdSecurityAuditEventVO[] = [];
      const audited = new PsdValidate({
        audit: { record: (e) => events.push(e) },
      });
      await expect(
        audited.validatePsdFile(
          makeFile("test.psd", new Uint8Array([0, 0, 0, 0])),
        ),
      ).rejects.toBeInstanceOf(PsdValidationError);
      expect(events).toHaveLength(1);
      expect(events[0]).toMatchObject({
        code: "INVALID_FORMAT",
        fileName: "test.psd",
      });
      expect(typeof events[0].sizeBytes).toBe("number");
      expect(typeof events[0].at).toBe("number");
      // no file contents leaked into the event
      expect(Object.keys(events[0]).sort()).toEqual([
        "at",
        "code",
        "fileName",
        "sizeBytes",
      ]);
    });

    it("emits one FILE_TOO_LARGE event for an oversized file", async () => {
      const events: PsdSecurityAuditEventVO[] = [];
      const audited = new PsdValidate({
        audit: { record: (e) => events.push(e) },
      });
      const big = makeFile("huge.psd", MAGIC);
      Object.defineProperty(big, "size", {
        value: 500_000_001,
        configurable: true,
      });
      await expect(audited.validatePsdFile(big)).rejects.toMatchObject({
        code: { value: "FILE_TOO_LARGE" },
      });
      expect(events).toHaveLength(1);
      expect(events[0].code).toBe("FILE_TOO_LARGE");
    });
  });

  describe("parsePsdFile", () => {
    it("parses a valid file into a document with the real layer count", async () => {
      const doc = await validate.parsePsdFile(
        makeFile("design.psd", makeMinimalPsd(4)),
      );
      expect(doc.layerCount).toBe(4);
      expect(doc.layers).toHaveLength(4);
    });

    it("parses a zero-length layer section into an empty document", async () => {
      const bytes = makeMinimalPsd(3);
      bytes[34] = 0;
      bytes[35] = 0;
      bytes[36] = 0;
      bytes[37] = 0;
      const doc = await validate.parsePsdFile(makeFile("empty.psd", bytes));
      expect(doc.layerCount).toBe(0);
      expect(doc.layers).toEqual([]);
    });
  });

  describe("validatePsdDocument", () => {
    const doc = {
      width: 1920,
      height: 1080,
      layerCount: 2,
      layers: [
        {
          id: "layer-0",
          name: "Layer 1",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
        {
          id: "layer-1",
          name: "Layer 2",
          visible: false,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
      ],
    } as const;

    it("returns valid=true for a well-formed document", () => {
      const result = validate.validatePsdDocument(doc);
      expect(result.valid).toBe(true);
      expect(result.errors).toEqual([]);
      expect(result.layerCount).toBe(2);
    });

    it("returns valid=false when layerCount does not match actual layers", () => {
      const bad = { ...doc, layerCount: 5 };
      const result = validate.validatePsdDocument(bad);
      expect(result.valid).toBe(false);
      expect(result.errors).toContain(
        "Declared layerCount 5 != actual layers 2",
      );
    });
  });
});
