// Test-discovery guard: vitest can silently discover 0 tests and still exit 0
// when the include pattern is wrong. This asserts tests were discovered.
import { readFileSync } from "node:fs";

try {
  const report = JSON.parse(readFileSync(process.argv[2], "utf8"));

  // Walk common vitest JSON reporter shapes to find test suites.
  const candidates = [
    report.results?.testResults,
    report.results?.testSuites,
    report.testResults,
    report.testSuites,
    report,
  ];
  let suites = [];
  for (const c of candidates) {
    if (Array.isArray(c) && c.length > 0) {
      suites = c;
      break;
    }
  }

  const files = suites.length;
  let tests = 0;
  for (const suite of suites) {
    if (suite.assertionResults && Array.isArray(suite.assertionResults)) {
      tests += suite.assertionResults.length;
    } else if (suite.tests && Array.isArray(suite.tests)) {
      tests += suite.tests.length;
    } else if (suite.numPassingTests !== undefined) {
      tests += suite.numPassingTests + (suite.numFailingTests || 0);
    }
  }

  console.log(`test-count: ${files} files / ${tests} tests`);
  if (files === 0 || tests === 0) {
    console.error("count guard failed: no tests discovered");
    process.exit(1);
  }
  console.log("count guard OK");
} catch (err) {
  console.error("count guard error:", err.message);
  process.exit(1);
}
