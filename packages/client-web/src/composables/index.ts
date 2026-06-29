/**
 * Tujuan: Entry point untuk ekspor shared composables.
 * Masalah: Perlu cara terpusat untuk mengakses berbagai logika bisnis (composables) yang digunakan oleh komponen-komponen klien.
 * Solusi: Mengekspor hook useRenderSession dan tipe terkait untuk digunakan di seluruh aplikasi klien.
 *
 * Shared Composables
 * ==================
 * 
 * Business logic shared across client components.
 * 
 * Manifest:
 * ---------
 * RENDER SESSION:
 * - Composable: useRenderSession
 *   - Role: Manages render job state, settings, and progress polling.
 *   - Signature: `useRenderSession() -> { state, actions }`
 *   - Requirements: `apiClient` adapter
 */

// Composables are now managed by Pinia stores in src/stores
export {};
