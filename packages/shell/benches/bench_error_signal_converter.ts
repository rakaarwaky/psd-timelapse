/**
 * Benchmark (AES704): regression guard for the error-signal conversion path
 * exercised on every failed API poll. Uses vitest's native bench runner
 * (`npx vitest bench`), never hand-rolled timing.
 */

import { bench, describe } from "vitest";

import { toErrorSignal } from "../../shared/src/shell/utility_error_signal_converter";

const apiErrorLike = {
  name: "ApiError",
  signal: {
    code: "HTTP_500",
    message: "boom",
    stage: "api",
    status: 500,
  },
};

const envelope = {
  error: { code: "CONFIG_UNAVAILABLE", message: "cold", stage: "config" },
  status: 503,
};

describe("toErrorSignal bench", () => {
  bench("ApiError marker shape", () => {
    toErrorSignal(apiErrorLike);
  });

  bench("envelope shape", () => {
    toErrorSignal(envelope);
  });

  bench("plain Error shape", () => {
    toErrorSignal(new Error("network down"));
  });
});
