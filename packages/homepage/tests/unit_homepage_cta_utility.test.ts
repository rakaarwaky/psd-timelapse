/**
 * Unit category (AES704): ctaStyle is a pure utility (no React) that returns a
 * style object keyed on the variant: "white" or "subtle".
 */

import { describe, expect, it } from "vitest";

import { ctaStyle } from "../../shared/src/common/utility_homepage_cta";

describe("ctaStyle utility unit", () => {
  it("returns white background + primary text color for variant white", () => {
    const style = ctaStyle("white");
    expect(style.background).toBe("var(--pt-on-background)");
    expect(style.color).toBe("var(--pt-background)");
    expect(style.border).toBe("1px solid var(--pt-outline)");
  });

  it("returns transparent background + on-surface text color for variant subtle", () => {
    const style = ctaStyle("subtle");
    expect(style.background).toBe("transparent");
    expect(style.color).toBe("var(--pt-on-surface)");
    expect(style.border).toBe("1px solid var(--pt-outline-variant)");
  });

  it("falls back to the subtle style for any non-white variant (else branch)", () => {
    const style = ctaStyle("invalid" as any);
    expect(style.background).toBe("transparent");
    expect(style.color).toBe("var(--pt-on-surface)");
    expect(style.border).toBe("1px solid var(--pt-outline-variant)");
    expect(style.background).not.toBe("var(--pt-on-background)");
  });
});
