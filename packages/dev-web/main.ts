/**
 * Dashboard Engine Entry Point
 * =============================
 * Tujuan: Bootstrap Vue app dengan Pinia state management dan Vue Router.
 * Masalah: Tidak ada router, navigasi berbasis v-if.
 * Solusi: Tambah vue-router untuk URL-based navigation.
 */
import './shared/styles/design-tokens.css';
import './shared/styles/scrollbar.css';
import './shared/styles/transitions.css';
import './shared/styles/tailwind.css';
import { createApp } from 'vue';
import { createPinia } from 'pinia';
import router from './router';
import App from './App.vue';

const app = createApp(App);
const pinia = createPinia();

app.use(pinia);
app.use(router);
app.mount('#app');
