/**
 * Shared test fixtures for the gallery package.
 *
 * Single source of truth for `RenderCompletedVO` and gallery view-model
 * factories consumed by both the component and container test files
 * (QA-S3-002). Importing from here keeps VO field changes in one place.
 */

import type { RenderCompletedVO } from "../../shared/src/client/taxonomy_client_vo";
import type {
  GalleryFeatured,
  GalleryItem,
} from "../src/surface_gallery_component";

/** Build a `RenderCompletedVO` with sensible defaults; override any field. */
export function makeCompletedRun(
  overrides: Partial<RenderCompletedVO> = {},
): RenderCompletedVO {
  return {
    runId: "run-1",
    inputPath: "/workspace/hoodie.psd",
    state: "completed",
    durationSeconds: 12,
    ...overrides,
  };
}

/** Build a `GalleryItem` view-model with sensible defaults. */
export function makeItem(overrides: Partial<GalleryItem> = {}): GalleryItem {
  return {
    id: "item-1",
    title: "Test Bomber",
    duration: "00:18",
    meta: "1080p",
    ...overrides,
  };
}

/** Build a `GalleryFeatured` view-model with sensible defaults. */
export function makeFeatured(
  overrides: Partial<GalleryFeatured> = {},
): GalleryFeatured {
  return {
    id: "feat-1",
    title: "Test Hoodie",
    duration: "00:22",
    meta: "1080p",
    path: "hoodie.psd",
    badges: ["Featured"],
    chips: ["1920×1080"],
    ...overrides,
  };
}
