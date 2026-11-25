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
 * Build a structurally valid minimal PSD: 26-byte header (8BPS magic,
 * version 1, width/height) + color mode data length (0) + image
 * resources length (0) + layer and mask info length + 2-byte layer count.
 */
function makeMinimalPsd(layerCount: number, width = 100, height = 50): Uint8Array {
  const bytes = new Uint8Array(26 + 4 + 4 + 4 + 2);
  bytes.set(MAGIC, 0);
  bytes[4] = 0x00; // version high
  bytes[5] = 0x01; // version low (1 = PSD)
  // bytes 6-11 reserved (must be 0)
  bytes[12] = 0x00; // channels high
  bytes[13] = 0x04; // channels low
  // height at bytes 14-17 (big-endian uint32)
  bytes[14] = (height >>> 24) & 0xff;
  bytes[15] = (height >>> 16) & 0xff;
  bytes[16] = (height >>> 8) & 0xff;
  bytes[17] = height & 0xff;
  // width at bytes 18-21 (big-endian uint32)
  bytes[18] = (width >>> 24) & 0xff;
  bytes[19] = (width >>> 16) & 0xff;
  bytes[20] = (width >>> 8) & 0xff;
  bytes[21] = width & 0xff;
  bytes[22] = 0x00; // depth high
  bytes[23] = 0x08; // depth low (8)
  bytes[24] = 0x00; // color mode high
  bytes[25] = 0x03; // color mode low (RGB)
  // color mode data length (bytes 26-29) = 0
  // image resources length (bytes 30-33) = 0
  // layer and mask info length (bytes 34-37) = 2
  bytes[34] = 0x00;
  bytes[35] = 0x00;
  bytes[36] = 0x00;
  bytes[37] = 0x02;
  // layer count (bytes 38-39, big-endian uint16)
  bytes[38] = (layerCount >>> 8) & 0xff;
  bytes[39] = layerCount & 0xff;
  return bytes;
}

describe("PsdValidate", () => {
  const validate = new PsdValidate();

  describe("validatePsdFile", () => {
    it("returns valid=true with the real layer count for a structurally valid .psd file", async () => {
      const result = await validate.validatePsdFile(makeFile("test.psd", makeMinimalPsd(3)));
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
        validate.validatePsdFile(makeFile("test.psd", new Uint8Array([0, 0, 0, 0]))),
      ).rejects.toMatchObject({ code: { value: "INVALID_FORMAT" } });
    });

    it("returns valid=true with layerCount 0 for a zero-length layer and mask info section", async () => {
      const bytes = makeMinimalPsd(3);
      // zero the layer and mask info length (bytes 34-37) → valid empty PSD
      bytes[34] = 0;
      bytes[35] = 0;
      bytes[36] = 0;
      bytes[37] = 0;
      const result = await validate.validatePsdFile(makeFile("empty.psd", bytes));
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
        validate.validatePsdFile(makeFile("short.psd", makeMinimalPsd(1).slice(0, 26))),
      ).rejects.toMatchObject({ code: { value: "TRUNCATED_LAYER_INFO" } });
    });

    it("throws PsdValidationError FILE_TOO_LARGE above MAX_PSD_FILE_SIZE_BYTES without reading the file", async () => {
      const big = makeFile("huge.psd", MAGIC);
      Object.defineProperty(big, "size", { value: 500_000_001, configurable: true });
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
      const result = await validate.validatePsdFile(makeFile("design.psd", makeMinimalPsd(2)));
      expect(result.summary).toHaveProperty("name", "design.psd");
      expect(result.summary).toHaveProperty("sizeBytes");
      expect(result.summary).toHaveProperty("type");
    });
  });

  describe("security audit sink", () => {
    it("emits exactly one event per rejection without logging file contents", async () => {
      const events: PsdSecurityAuditEventVO[] = [];
      const audited = new PsdValidate({ audit: { record: (e) => events.push(e) } });
      await expect(
        audited.validatePsdFile(makeFile("test.psd", new Uint8Array([0, 0, 0, 0]))),
      ).rejects.toBeInstanceOf(PsdValidationError);
      expect(events).toHaveLength(1);
      expect(events[0]).toMatchObject({ code: "INVALID_FORMAT", fileName: "test.psd" });
      expect(typeof events[0].sizeBytes).toBe("number");
      expect(typeof events[0].at).toBe("number");
      // no file contents leaked into the event
      expect(Object.keys(events[0]).sort()).toEqual(["at", "code", "fileName", "sizeBytes"]);
    });

    it("emits one FILE_TOO_LARGE event for an oversized file", async () => {
      const events: PsdSecurityAuditEventVO[] = [];
      const audited = new PsdValidate({ audit: { record: (e) => events.push(e) } });
      const big = makeFile("huge.psd", MAGIC);
      Object.defineProperty(big, "size", { value: 500_000_001, configurable: true });
      await expect(audited.validatePsdFile(big)).rejects.toMatchObject({ code: { value: "FILE_TOO_LARGE" } });
      expect(events).toHaveLength(1);
      expect(events[0].code).toBe("FILE_TOO_LARGE");
    });
  });

  describe("parsePsdFile", () => {
    it("parses a valid file into a document with the real layer count", async () => {
      const doc = await validate.parsePsdFile(makeFile("design.psd", makeMinimalPsd(4)));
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
        { id: "layer-0", name: "Layer 1", visible: true, bounds: { x: 0, y: 0, width: 100, height: 100 } },
        { id: "layer-1", name: "Layer 2", visible: false, bounds: { x: 0, y: 0, width: 100, height: 100 } },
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
      expect(result.errors).toContain("Declared layerCount 5 != actual layers 2");
    });
  });
});