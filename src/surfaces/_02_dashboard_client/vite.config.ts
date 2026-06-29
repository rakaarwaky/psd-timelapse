/**
 * Tujuan: Konfigurasi build Vite khusus untuk sub-proyek Client Dashboard.
 * Masalah: Proyek klien memiliki kebutuhan port, output directory, dan resolusi alias yang berbeda dari dashboard utama.
 * Solusi: Mendefinisikan aturan build yang mengarahkan output ke dist/client dan memfasilitasi pengembangan lokal pada port 3000.
 */
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://127.0.0.1:8000',
        ws: true,
      },
    },
  },
  build: {
    outDir: '../../dist/client',
    emptyOutDir: true,
  },
  resolve: {
    alias: {
      '@': '/src',
    },
  },
});
