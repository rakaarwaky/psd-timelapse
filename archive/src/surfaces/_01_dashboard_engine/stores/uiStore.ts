/**
 * Module: stores/uiStore.ts
 *
 * Tujuan:
 *    Store untuk global UI state dan theme management.
 *
 * Masalah:
 *    Frontend perlu state management untuk theme, sidebar, notifications, dll.
 *
 * Solusi:
 *    Pinia store dengan actions untuk UI state management.
 */

import { defineStore } from 'pinia';
import { ref, computed } from 'vue';

export type Theme = 'light' | 'dark' | 'system';
export type SidebarState = 'expanded' | 'collapsed' | 'mini';
export type ViewMode = 'grid' | 'list';

export const useUIStore = defineStore('ui', () => {
  // State
  const theme = ref<Theme>('system');
  const sidebarState = ref<SidebarState>('expanded');
  const viewMode = ref<ViewMode>('grid');
  const isLoading = ref(false);
  const notifications = ref<{ id: string; message: string; type: 'info' | 'success' | 'warning' | 'error' }[]>([]);

  // Computed
  const isDark = computed(() => {
    if (theme.value === 'system') {
      return window.matchMedia('(prefers-color-scheme: dark)').matches;
    }
    return theme.value === 'dark';
  });
  const isSidebarExpanded = computed(() => sidebarState.value === 'expanded');
  const isSidebarCollapsed = computed(() => sidebarState.value === 'collapsed');
  const notificationCount = computed(() => notifications.value.length);

  // Actions
  function setTheme(newTheme: Theme) {
    theme.value = newTheme;
    applyTheme();
  }

  function applyTheme() {
    const root = document.documentElement;
    if (isDark.value) {
      root.classList.add('dark');
      root.setAttribute('data-theme', 'dark');
    } else {
      root.classList.remove('dark');
      root.setAttribute('data-theme', 'light');
    }
  }

  function toggleSidebar() {
    sidebarState.value = isSidebarExpanded.value ? 'collapsed' : 'expanded';
  }

  function setSidebarState(state: SidebarState) {
    sidebarState.value = state;
  }

  function setViewMode(mode: ViewMode) {
    viewMode.value = mode;
  }

  function setLoading(loading: boolean) {
    isLoading.value = loading;
  }

  function addNotification(
    message: string,
    type: 'info' | 'success' | 'warning' | 'error' = 'info'
  ) {
    const id = Date.now().toString();
    notifications.value.push({ id, message, type });
    // Auto remove after 5 seconds
    setTimeout(() => removeNotification(id), 5000);
    return id;
  }

  function removeNotification(id: string) {
    notifications.value = notifications.value.filter((n) => n.id !== id);
  }

  function clearNotifications() {
    notifications.value = [];
  }

  // Initialize theme on store creation
  function initTheme() {
    applyTheme();
  }

  initTheme();

  return {
    // State
    theme,
    sidebarState,
    viewMode,
    isLoading,
    notifications,
    // Computed
    isDark,
    isSidebarExpanded,
    isSidebarCollapsed,
    notificationCount,
    // Actions
    setTheme,
    applyTheme,
    toggleSidebar,
    setSidebarState,
    setViewMode,
    setLoading,
    addNotification,
    removeNotification,
    clearNotifications,
  };
});
