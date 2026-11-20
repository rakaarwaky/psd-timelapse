/**
 * Benchmark for PSD parse performance (AES704 coverage).
 *
 * Measures parsePsdFile latency over a synthetic PSD File so a future
 * Web Worker offload decision can be data-driven. Profiling trigger:
 * if p95 > 500 ms on a 100 MB fixture, open a worker-offload PR.
 */

import { bench } from "vitest";
import { parsePsdFile } from "../../shared/src/psd/utility_psd_parser.js";

const MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]);
const header = new Uint8Array(26);
header.set(MAGIC, 0);
header[10] = 0;
header[11] = 3; // layer count = 3

function makeFile(sizeBytes: number): File {
  const bytes = new Uint8Array(sizeBytes);
  bytes.set(header, 0);
  return new File([bytes], "bench.psd", { type: "image/vnd.adobe.photoshop" });
}

bench("parsePsdFile small PSD", async () => {
  await parsePsdFile(makeFile(1_000));
});

bench("parsePsdFile large PSD", async () => {
  await parsePsdFile(makeFile(10_000_000));
});
