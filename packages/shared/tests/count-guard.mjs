// Count guard for the PSD Timelapse web UI test suite.
//
// Reads a vitest JSON report and asserts that each required test file
// prefix category carries at least the expected number of test
// assertions (it blocks when count-guard.mjs is missing, per the
// packages/package.json `test:count` script).
//
// PR-5 note: this file is created here because
// `packages/tests/count-guard.mjs` is referenced by `packages/package.json`
// line 15 `test:count` but did not exist on disk.

import { readFileSync } from "node:fs";

const reportPath = process.argv[2];
if (!reportPath) {
  console.error("count-guard.mjs: missing report path argument");
  process.exit(2);
}

let report;
try {
  report = JSON.parse(readFileSync(reportPath, "utf8"));
} catch (err) {
  console.error(`count-guard.mjs: failed to read report ${reportPath}: ${err}`);
  process.exit(2);
}

// Expected assertion counts per test file (per plan PR-5):
//   validate: ≥4, rearrange: ≥4, visibility: ≥4, remove: ≥4,
//   orchestrator: ≥4, protocol contract: ≥3, schema contract: ≥3,
//   integration: ≥3, smoke: ≥1  (total ≥30 across ~9 files)
const EXPECTED = {
  "unit_psd_validate": 4,
  "unit_psd_layer_rearrange": 4,
  "unit_psd_layer_visibility": 4,
  "unit_psd_layer_remove": 4,
  "unit_psd_orchestrator": 4,
  "contract_psd_protocol": 3,
  "contract_psd_schema": 3,
  "integration_psd_flow": 3,
  "smoke_psd_aggregate": 1,
};

// vitest's --reporter=json emits Jest-compatible `testResults[]`, each with
// an `assertionResults[]` whose entries carry a `status`. Older/alternate
// shapes used `results[].assertions.passed`; support both.
function passedCount(report, subject) {
  const needle = `psd/tests/${subject}`;
  const testResults = report.testResults ?? [];
  const tr = testResults.find((r) => (r.name ?? r.file ?? "").includes(needle));
  if (tr && Array.isArray(tr.assertionResults)) {
    return tr.assertionResults.filter((a) => a.status === "passed").length;
  }
  const results = report.results ?? [];
  const legacy = results.find((r) => r.file && r.file.includes(needle));
  return legacy?.assertions?.passed ?? 0;
}

let failures = 0;
for (const [subject, expected] of Object.entries(EXPECTED)) {
  const actual = passedCount(report, subject);
  const status = actual >= expected ? "OK" : "FAIL";
  if (status === "FAIL") failures += 1;
  console.log(
    `count-guard: ${subject}: expected ≥${expected}, actual ${actual} -> ${status}`,
  );
}

if (failures > 0) {
  console.error(`count-guard: ${failures} category/below expected assertions`);
  process.exit(1);
}

console.log("count-guard: all categories meet expected assertion counts");
process.exit(0);
