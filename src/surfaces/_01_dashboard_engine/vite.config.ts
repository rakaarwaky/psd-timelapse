/**
 * Tujuan: Konfigurasi sistem build dan bundling menggunakan Vite.
 * Masalah: Pengembangan frontend membutuhkan fitur-fitur seperti Hot Module Replacement (HMR), optimasi bundle (code splitting), dan proxy API yang transparan.
 * Solusi: Mengimplementasikan konfigurasi Vite yang dioptimalkan dengan pembagian chunk vendor, alias path @, dan server proxy terintegrasi.
 *
 * Vite Configuration - Production Ready
 * ======================================
 * Enhanced configuration with environment handling, bundle optimization, and proxy.
 */
import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath } from 'url';
import { dirname, resolve } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

export default defineConfig(({ mode }) => {
  // Load env file based on `mode` in the current working directory.
  const env = loadEnv(mode, __dirname, '');

  const isProduction = mode === 'production';

  return {
    plugins: [vue()],
    root: resolve(__dirname),
    base: isProduction ? '/' : '/',

    build: {
      outDir: resolve(__dirname, 'dist'),
      emptyOutDir: true,
      sourcemap: !isProduction,
      // Keep Vite 7 typing strict by using esbuild minifier.
      minify: isProduction ? 'esbuild' : false,
      target: 'es2020',
      rollupOptions: {
        output: {
          manualChunks: {
            // Split vendor chunks for better caching
            'vue-vendor': ['vue', 'vue-router', 'pinia'],
            'ui-vendor': ['naive-ui', '@vicons/ionicons5'],
            'terminal-vendor': ['@xterm/xterm', '@xterm/addon-fit'],
          },
        },
      },
    },

    resolve: {
      alias: {
        '@': resolve(__dirname),
      },
    },

    server: {
      host: '0.0.0.0',
      port: 5173,
      strictPort: true,
      watch: {
        ignored: ['**/playwright-report/**', '**/test-results/**', '**/playwright/.cache/**']
      },
      // Proxy API requests to backend during development
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: true,
          ws: true,
        },
        '/ws': {
          target: 'ws://127.0.0.1:8000',
          ws: true,
        },
      },
    },

    preview: {
      host: '0.0.0.0',
      port: 4173,
    },

    // Optimize dependencies
    optimizeDeps: {
      include: ['vue', 'vue-router', 'pinia', 'naive-ui'],
    },

    // Define environment variables
    define: {
      __APP_VERSION__: JSON.stringify(env.VITE_APP_VERSION || '1.0.0'),
    },
  };
});
