// Test-discovery guard: vitest can silently discover 0 tests and still exit 0
// when the include pattern is wrong. This asserts tests were discovered.
import { readFileSync } from "node:fs";

const report = JSON.parse(readFileSync(process.argv[2], "utf8"));
const files = report.numTotalTestSuites ?? report.testResults?.length ?? 0;
const tests = report.numTotalTests ?? 0;

console.log(`test-count: ${files} files / ${tests} tests`);
if (files === 0 || tests === 0) {
  console.error("count guard failed: no tests discovered");
  process.exitCode = 1;
} else {
  console.log("count guard OK");
}
