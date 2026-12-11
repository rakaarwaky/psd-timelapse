/**
 * Unit category (AES103): the `hasDocument` status/previewUrl gate in
 * StudioLanding (defect G2).
 *
 * The canvas shows document content only when BOTH hold:
 *   - `status === "ready"` (an inspect actually completed), and
 *   - `previewUrl` is set (a composite preview exists to render).
 * Otherwise the empty-state dropzone is shown.
 *
 * `previewUrl` is currently only ever `undefined` client-side: the real
 * preview image lands with the backend preview endpoint (a follow-up). The
 * gate logic is therefore exercised here by passing `previewUrl` directly
 * as a prop, which is exactly how the container will feed it once that
 * endpoint exists. The comment at the gate in
 * `surface_studio_landing_component.tsx` documents the same deferral.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StudioLanding } from "../src/surface_studio_landing_component";

const READY_PREVIEW = "data:image/png;base64,iVBORw0KGgo=";

function renderLanding(
  props: Partial<Parameters<typeof StudioLanding>[0]> = {},
) {
  return render(<StudioLanding {...props} />);
}

describe("StudioLanding — hasDocument status/previewUrl gate (G2)", () => {
  it("shows the document frame when status=ready and previewUrl is set", () => {
    renderLanding({ status: "ready", previewUrl: READY_PREVIEW });
    // The preview image is rendered, and the empty dropzone is gone.
    expect(screen.getByTestId("studio-canvas-preview-img")).toBeInTheDocument();
    expect(
      screen.queryByTestId("studio-canvas-empty-dropzone"),
    ).not.toBeInTheDocument();
  });

  it("shows the empty dropzone when status is not ready (previewUrl set)", () => {
    renderLanding({ status: "loading", previewUrl: READY_PREVIEW });
    expect(
      screen.getByTestId("studio-canvas-empty-dropzone"),
    ).toBeInTheDocument();
    expect(
      screen.queryByTestId("studio-canvas-preview-img"),
    ).not.toBeInTheDocument();
  });

  it("shows the empty dropzone when status=ready but previewUrl is undefined", () => {
    renderLanding({ status: "ready", previewUrl: undefined });
    expect(
      screen.getByTestId("studio-canvas-empty-dropzone"),
    ).toBeInTheDocument();
    expect(
      screen.queryByTestId("studio-canvas-preview-img"),
    ).not.toBeInTheDocument();
  });

  it("shows the empty dropzone when both status and previewUrl are absent", () => {
    renderLanding({});
    expect(
      screen.getByTestId("studio-canvas-empty-dropzone"),
    ).toBeInTheDocument();
    expect(
      screen.queryByTestId("studio-canvas-preview-img"),
    ).not.toBeInTheDocument();
  });

  it("drops a javascript: previewUrl and shows the document frame without an img", () => {
    // status=ready + a hostile previewUrl: the gate is satisfied, so the
    // document frame renders, but sanitizePreviewUrl strips the URL so no
    // <img> is mounted (the SVG placeholder shows instead).
    renderLanding({ status: "ready", previewUrl: "javascript:alert(1)" });
    expect(
      screen.queryByTestId("studio-canvas-preview-img"),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByTestId("studio-canvas-empty-dropzone"),
    ).not.toBeInTheDocument();
  });
});
