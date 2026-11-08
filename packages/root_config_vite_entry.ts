/// <reference types="vitest/config" />
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const here = fileURLToPath(new URL(".", import.meta.url));

const aliases: Record<string, string> = {
  "@shared/api": here + "shared/api",
  "@shared/common": here + "shared/common",
  "@shared": here + "shared/src",
  "@shell": here + "shell/src",
  "@input": here + "input/src",
  "@config": here + "config/src",
  "@run": here + "run/src",
  "@progress": here + "progress/src",
  "@errors": here + "errors/src",
  "@output": here + "output/src",
  "@queue": here + "queue/src",
  "@homepage": here + "homepage/src",
};

export default defineConfig({
  plugins: [react()],
  resolve: { alias: aliases },
  server: {
    port: 5173,
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./tests/fixture_test_setup.ts"],
    css: false,
    include: ["*/tests/**/*.test.ts?(x)", "tests/**/*.test.ts?(x)"],
  },
});
