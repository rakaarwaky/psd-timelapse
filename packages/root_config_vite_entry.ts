/// <reference types="vitest/config" />
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const here = fileURLToPath(new URL(".", import.meta.url));

const aliases: Record<string, string> = {
  "@shared/api": here + "shared/api",
  "@shared/common": here + "shared/common",
  "@shared": here + "shared/src",
  "@header": here + "header/src",
  "@footer": here + "footer/src",
  "@shell": here + "shell/src",
  "@input": here + "input/src",
  "@config": here + "config/src",
  "@run": here + "run/src",
  "@progress": here + "progress/src",
  "@errors": here + "errors/src",
  "@output": here + "output/src",
  "@queue": here + "queue/src",
  "@home": here + "home/src",
  "@client": here + "client/src",
  "@psd": here + "psd/src",
};

export default defineConfig({
  plugins: [react()],
  resolve: { alias: aliases },
  server: {
    port: 5173,
    proxy: {
      // Forward every /api/* call from the Vite dev server to the local
      // FastAPI psd-api backend so login (and all client API traffic) reach
      // http://127.0.0.1:8000 while developing against a live backend.
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        secure: false,
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    css: false,
    include: ["*/tests/**/*.test.ts?(x)", "tests/**/*.test.ts?(x)"],
    setupFiles: ["./root_test_entry.ts"],
    pool: "forks",
    poolOptions: {
      forks: {
        // Limit concurrent workers: the default threads pool spawns one per CPU
        // and the v8 coverage collector occasionally kills workers mid-run on
        // memory-constrained hosts (ERR_IPC_CHANNEL_CLOSED). Two forks is
        // enough to keep coverage parallel without the channel-closed flake.
        maxForks: 2,
        minForks: 1,
      },
    },
    coverage: {
      provider: "v8",
      include: [here + "gallery/src/**", "psd/src/**/*.ts"],
      reporter: ["text", "json-summary"],
      thresholds: {
        statements: 80,
        branches: 75,
        functions: 80,
        lines: 80,
      },
    },
  },
});
