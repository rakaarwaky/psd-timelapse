// Test-discovery guard: vitest can silently discover 0 tests and still exit 0
// when the include pattern is wrong. This asserts tests were discovered.
// Handles both vitest JSON reporter shapes:
//   - top-level numTotalTestSuites / numTotalTests
//   - results.testResults (suite array with assertionResults / tests)
import { readFileSync } from "node:fs";

const report = JSON.parse(readFileSync(process.argv[2], "utf8"));

let files = report.numTotalTestSuites ?? 0;
let tests = report.numTotalTests ?? 0;

const suites = report.results?.testResults ?? report.testResults ?? report.testSuites ?? [];
if (files === 0 && Array.isArray(suites)) {
  files = suites.length;
}
if (tests === 0 && Array.isArray(suites)) {
  for (const suite of suites) {
    if (suite.assertionResults && Array.isArray(suite.assertionResults)) {
      tests += suite.assertionResults.length;
    } else if (suite.tests && Array.isArray(suite.tests)) {
      tests += suite.tests.length;
    } else if (suite.numPassingTests !== undefined) {
      tests += suite.numPassingTests + (suite.numFailingTests || 0);
    }
  }
}

console.log(`test-count: ${files} files / ${tests} tests`);
if (files === 0 || tests === 0) {
  console.error("count guard failed: no tests discovered");
  process.exitCode = 1;
} else {
  console.log("count guard OK");
}
