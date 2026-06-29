/**
 * Vue Router Configuration
 * ========================
 * Tujuan: Menyediakan routing URL-based untuk Dashboard Engine.
 * Masalah: MissionControl.vue monolitik dengan 8 halaman inline v-if tidak scalable.
 * Solusi: vue-router dengan lazy-loaded page components dan auth guard.
 */
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';
import { authService } from '@/shared/api/services';

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/pages/LoginPage.vue'),
    meta: { requiresAuth: false, layout: 'blank' },
  },
  {
    path: '/vrt-preview',
    name: 'VrtPreview',
    component: () => import('@/pages/VrtPreviewPage.vue'),
    meta: { requiresAuth: false, layout: 'blank' },
  },
  {
    path: '/',
    component: () => import('@/pages/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/pages/DashboardPage.vue'),
      },
      {
        path: 'projects',
        name: 'Projects',
        component: () => import('@/pages/ProjectsPage.vue'),
      },
      {
        path: 'media',
        name: 'Media',
        component: () => import('@/pages/MediaPage.vue'),
      },
      {
        path: 'rendering',
        name: 'Rendering',
        component: () => import('@/pages/RenderingPage.vue'),
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('@/pages/UsersPage.vue'),
      },
      {
        path: 'system',
        name: 'System',
        component: () => import('@/pages/SystemPage.vue'),
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/pages/SettingsPage.vue'),
      },
      {
        path: 'api-reference',
        name: 'ApiReference',
        component: () => import('@/pages/ApiReferencePage.vue'),
      },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

// Auth guard
router.beforeEach((to, _from, next) => {
  const requiresAuth = to.matched.some(r => r.meta.requiresAuth !== false);
  const isAuthenticated = authService.isAuthenticated();

  if (requiresAuth && !isAuthenticated) {
    next({ name: 'Login', query: { redirect: to.fullPath } });
  } else if (to.name === 'Login' && isAuthenticated) {
    next({ name: 'Dashboard' });
  } else {
    next();
  }
});

export default router;
