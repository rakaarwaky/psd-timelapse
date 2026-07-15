/**
 * Tujuan: Routing untuk Dashboard Client
 * Masalah: Aplikasi membutuhkan navigasi antar halaman tanpa me-reload penuh
 * Solusi: Menggunakan vue-router dengan 4 rute utama (Home, Render, History, Settings)
 */
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Home',
    // lazy-loaded component
    component: () => import('./pages/HomePage.vue'),
  },
  {
    path: '/render',
    name: 'Render',
    component: () => import('./pages/RenderPage.vue'),
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('./pages/HistoryPage.vue'),
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('./pages/SettingsPage.vue'),
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
