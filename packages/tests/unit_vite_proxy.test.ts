// @vitest-environment node

/**
 * Unit tests for the Vite dev-server /api proxy config.
 */

import { describe, expect, it } from "vitest";

import userConfig from "../root_config_vite_entry";

describe("Vite dev-server proxy", () => {
  it("server.port is 5173", () => {
    expect(userConfig.server?.port).toBe(5173);
  });

  it("server.proxy /api targets psd-api :8000 without rewrite", () => {
    const proxy = userConfig.server?.proxy;
    expect(proxy).toBeDefined();
    const api = proxy!["/api"];
    expect(typeof api).toBe("object");
    expect(api).not.toBeNull();
    const target = (api as { target?: string }).target;
    const changeOrigin = (api as { changeOrigin?: boolean }).changeOrigin;
    const rewrite = (api as { rewrite?: (p: string) => string }).rewrite;
    const secure = (api as { secure?: boolean }).secure;
    expect(target).toBe("http://127.0.0.1:8000");
    expect(changeOrigin).toBe(true);
    expect(rewrite).toBeUndefined();
    expect(secure).not.toBe(true);
  });
});
