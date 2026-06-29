/**
 * Tujuan: Titik masuk utama (bootstrap) aplikasi Vue klien.
 * Masalah: Aplikasi membutuhkan inisialisasi framework, mounting ke DOM, dan penyiapan runtime global.
 * Solusi: Menginisialisasi instance Vue, menghubungkan komponen root App.vue, dan merender aplikasi ke elemen <div id="app">.
 *
 * Main entry point for the Vue application
 */
import { createApp } from 'vue';
import { createPinia } from 'pinia';
import App from './App.vue';
import router from './router';

const app = createApp(App);
const pinia = createPinia();

// Check if __TAURI__ exists for explicit detection
// @ts-ignore
window.__TAURI_INTERNALS__ = window.__TAURI_INTERNALS__ || null;

app.use(pinia);
app.use(router);
app.mount('#app');
