/**
 * Tujuan: Menyediakan konfigurasi dasar dan utilitas untuk interaksi API.
 * Masalah: Perlu cara seragam untuk membangun URL API dan menentukan header otentikasi di seluruh aplikasi.
 * Solusi: Mengekspor konstanta API_BASE_URL dan fungsi helper getApiUrl serta getAuthHeaders.
 *
 * Shared API Configuration
 * ========================
 */

// Default to /api for relative calls when served by FastAPI, 
// or fallback to localhost:8000/api during separate dev server usage.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || (typeof window !== 'undefined' ? `${window.location.origin}/api` : 'http://localhost:8000/api');

/**
 * Build a full API URL from a path.
 * Handles leading/trailing slashes.
 */
export function getApiUrl(path: string): string {
  const baseUrl = API_BASE_URL.replace(/\/$/, '');
  const cleanPath = path.replace(/^\//, '');
  return `${baseUrl}/${cleanPath}`;
}

/**
 * Setup global fetch headers or interceptors if needed later.
 */
export function getAuthHeaders(): HeadersInit {
  return {
    'Content-Type': 'application/json',
  };
}
