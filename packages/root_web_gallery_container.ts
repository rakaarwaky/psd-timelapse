/**
 * Gallery smart container for the PSD Timelapse AES root layer.
 *
 * Wraps GallerySurface with live client data. Fetches completed runs
 * via listCompletedRuns, resolves video object-URLs lazily on play via
 * downloadOutput, and revokes on close.
 */

import {
  useState,
  useEffect,
  useCallback,
  useRef,
  createElement,
} from "react";

import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import {
  GallerySurface,
  type GalleryFeatured,
  type GalleryItem,
} from "./gallery/src/surface_gallery_component";
import { listCompletedRuns, downloadOutput } from "./root_web_container_entry.js";

// ---------------------------------------------------------------------------
// Gallery smart container
// ---------------------------------------------------------------------------

/**
 * GalleryContainer wraps GallerySurface with live client data.
 * Fetches completed runs via `listCompletedRuns`, resolves video
 * object-URLs lazily on play via `downloadOutput`, and revokes on close.
 */
export function GalleryContainer() {
  const client = useOptionalClient();
  const [state, setState] = useState<{
    status: "loading" | "ready" | "error";
    items: GalleryItem[];
    featured?: GalleryFeatured;
  }>({ status: "loading", items: [] });

  const load = useCallback(async () => {
    if (!client) {
      setState({ status: "ready", items: [] });
      return;
    }
    try {
      const runs = await listCompletedRuns(client);
      const mapped: GalleryItem[] = runs.map((r) => {
        const stem = r.inputPath.split("/").pop()?.replace(/\.psd$/i, "") ?? r.runId;
        return {
          id: r.runId,
          title: stem,
          duration: r.durationSeconds != null ? `${r.durationSeconds}s` : "—",
          meta: r.state,
        };
      });
      const featured: GalleryFeatured | undefined = mapped[0]
        ? {
            ...mapped[0],
            path: runs[0].inputPath,
            badges: [runs[0].state],
            chips: [],
          }
        : undefined;
      setState({ status: "ready", items: mapped, featured });
    } catch {
      setState({ status: "error", items: [] });
    }
  }, [client]);

  useEffect(() => {
    void load();
  }, [load]);

  const urlsRef = useRef<Map<string, string>>(new Map());
  const pendingRef = useRef<Set<string>>(new Set());

  const handlePlay = useCallback(
    async (id: string) => {
      if (!client) return;
      if (urlsRef.current.has(id) || pendingRef.current.has(id)) return;
      pendingRef.current.add(id);
      try {
        const { blob } = await downloadOutput(client, id);
        const url = URL.createObjectURL(blob);
        let evictedId: string | undefined;
        // Bound to 2 concurrent object-URLs; evict oldest when exceeded.
        if (urlsRef.current.size >= 2) {
          const oldest = urlsRef.current.keys().next().value!;
          URL.revokeObjectURL(urlsRef.current.get(oldest)!);
          urlsRef.current.delete(oldest);
          evictedId = oldest;
        }
        urlsRef.current.set(id, url);

        setState((prev) => {
          const items = prev.items.map((item) => {
            if (item.id === id) return { ...item, videoUrl: url };
            if (evictedId && item.id === evictedId) return { ...item, videoUrl: undefined };
            return item;
          });
          let featured = prev.featured;
          if (featured) {
            if (featured.id === id) {
              featured = { ...featured, videoUrl: url };
            } else if (evictedId && featured.id === evictedId) {
              featured = { ...featured, videoUrl: undefined };
            }
          }
          return { ...prev, items, featured };
        });
      } catch {
        // download failed; modal shows placeholder
      } finally {
        pendingRef.current.delete(id);
      }
    },
    [client],
  );

  const handleClose = useCallback(() => {
    urlsRef.current.forEach((url: string) => URL.revokeObjectURL(url));
    urlsRef.current.clear();
    setState((prev) => ({
      ...prev,
      items: prev.items.map((item) =>
        item.videoUrl ? { ...item, videoUrl: undefined } : item,
      ),
      featured: prev.featured?.videoUrl
        ? { ...prev.featured, videoUrl: undefined }
        : prev.featured,
    }));
  }, []);

  useEffect(() => {
    return () => {
      urlsRef.current.forEach((url: string) => URL.revokeObjectURL(url));
      urlsRef.current.clear();
    };
  }, []);

  const handleDownload = useCallback(
    (id: string) => {
      if (!client) return;
      const { blob, filename } = {} as { blob: Blob; filename: string };
      downloadOutput(client, id).then(({ blob: b, filename: f }) => {
        triggerBrowserDownload(b, f);
      });
    },
    [client],
  );

  return createElement(GallerySurface, {
    featured: state.featured ?? null,
    recent: state.featured
      ? state.items.filter((item) => item.id !== state.featured!.id)
      : state.items,
    completedCount: state.items.length,
    loading: state.status === "loading",
    onPlay: (id: string) => void handlePlay(id),
    onDownload: (id: string) => void handleDownload(id),
    onRefresh: () => void load(),
    onClose: handleClose,
  });
}

function triggerBrowserDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
