/**
 * Gallery smart container (AES root layer).
 *
 * Wraps GallerySurface with live client data. Fetches completed runs via
 * listCompletedRunsAggregate, resolves video object-URLs lazily on play via
 * downloadOutputAggregate, and revokes on close.
 */

import { useCallback, useEffect, useRef, useState, createElement } from "react";

import type {
  GalleryFeatured,
  GalleryItem,
} from "./gallery/src/surface_gallery_component";
import { GallerySurface } from "./gallery/src/surface_gallery_component";
import { useOptionalClient } from "./shell/src/surface_client_hook.js";
import {
  downloadOutputAggregate,
  listCompletedRunsAggregate,
  triggerBrowserDownload,
} from "./root_web_container_entry.js";

export function GalleryContainer() {
  const client = useOptionalClient();
  // Single-use hand-off from the Queue completed-card navigation: consume
  // `gallery:selectedRunId` on mount so the play modal auto-opens once.
  const [initialActiveModalId] = useState<string | null>(() => {
    try {
      const id = sessionStorage.getItem("gallery:selectedRunId");
      if (id) sessionStorage.removeItem("gallery:selectedRunId");
      return id;
    } catch {
      return null;
    }
  });
  const [state, setState] = useState<{
    status: "loading" | "ready" | "error";
    items: GalleryItem[];
    featured?: GalleryFeatured;
    error?: { code: string; message: string };
  }>({ status: "loading", items: [] });

  const urlsRef = useRef<Map<string, string>>(new Map());
  const pendingRef = useRef<Set<string>>(new Set());

  const load = useCallback(async () => {
    if (!client) {
      setState({ status: "ready", items: [] });
      return;
    }
    try {
      const runs = await listCompletedRunsAggregate(client);
      const mapped: GalleryItem[] = runs.map((r) => {
        const stem =
          r.inputPath
            .split("/")
            .pop()
            ?.replace(/\.psd$/i, "") ?? r.runId;
        return {
          id: r.runId,
          title: stem,
          duration: r.durationSeconds != null ? `${r.durationSeconds}s` : "—",
          meta: r.state,
          // A play may have resolved (auto-open) before the runs list did;
          // re-attach the already-minted object URL so the modal gets its video.
          videoUrl: urlsRef.current.get(r.runId),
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
    } catch (e) {
      const message = e instanceof Error ? e.message : "Unknown error";
      setState({
        status: "error",
        items: [],
        error: { code: "LOAD_FAILED", message },
      });
    }
  }, [client]);

  useEffect(() => {
    void load();
  }, [load]);

  const handlePlay = useCallback(
    async (id: string) => {
      if (!client) return;
      if (urlsRef.current.has(id) || pendingRef.current.has(id)) return;
      pendingRef.current.add(id);
      try {
        const { blob } = await downloadOutputAggregate(client, id);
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
            if (evictedId && item.id === evictedId)
              return { ...item, videoUrl: undefined };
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

  // Revoke all active object-URLs on unmount
  useEffect(() => {
    return () => {
      urlsRef.current.forEach((url: string) => URL.revokeObjectURL(url));
      urlsRef.current.clear();
    };
  }, []);

  const handleDownload = useCallback(
    async (id: string) => {
      if (!client) return;
      const { blob, filename } = await downloadOutputAggregate(client, id);
      triggerBrowserDownload(blob, filename);
    },
    [client],
  );

  const recentItems = state.featured
    ? state.items.filter((item) => item.id !== state.featured!.id)
    : state.items;

  return createElement(GallerySurface, {
    featured: state.featured ?? null,
    recent: recentItems,
    completedCount: state.items.length,
    loading: state.status === "loading",
    error: state.status === "error" ? state.error : null,
    onPlay: handlePlay,
    onDownload: handleDownload,
    onDownloadError: () => {},
    onRefresh: () => void load(),
    onClose: handleClose,
    initialActiveModalId,
  });
}
