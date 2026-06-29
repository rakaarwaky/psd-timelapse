/**
 * Tujuan: Entry point untuk ekspor komponen UI klien.
 * Masalah: Mengimpor komponen individual secara langsung dari file .vue dapat menyulitkan refactoring dan organisasi kode.
 * Solusi: Mengekspor kembali semua komponen utama klien untuk mempermudah konsumsi oleh parent component atau router.
 *
 * Component exports from the components folder
 */
export { default as VideoPlayer } from './VideoPlayer.vue';
export { default as RenderProgress } from './RenderProgress.vue';
export { default as AppLayout } from './AppLayout.vue';
export { default as DropZone } from './DropZone.vue';
export { default as JobCard } from './JobCard.vue';
export { default as RenderConfigForm } from './RenderConfigForm.vue';
export { default as StatusBadge } from './StatusBadge.vue';
