// Test-discovery guard: vitest can silently discover 0 tests and still exit 0
// when the include pattern is wrong. This asserts the exact baseline
// (18 files / 67 tests) so a discovery regression fails loudly.
import { readFileSync } from "node:fs";

const report = JSON.parse(readFileSync(process.argv[2], "utf8"));
const files = report.testResults.length;
const tests = report.testResults.reduce(
  (a, r) => a + r.assertionResults.length,
  0,
);
console.log(`test-count: ${files} files / ${tests} tests`);
if (files !== 18 || tests !== 67) {
  console.error(
    `count guard failed: expected 18 files / 67 tests, got ${files} files / ${tests} tests`,
  );
  process.exit(1);
}
console.log("count guard: 18 files / 67 tests OK");
