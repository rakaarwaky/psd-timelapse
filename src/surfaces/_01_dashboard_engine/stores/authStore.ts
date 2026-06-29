/**
 * Auth Store (Pinia)
 * ==================
 * Tujuan: Centralized auth state management.
 * Masalah: Auth state tersebar di localStorage tanpa reactive updates.
 * Solusi: Pinia store yang wrap authService dengan reactive state.
 */
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { authService, type User, type LoginCredentials, type RegisterCredentials } from '@/shared/api/services';

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null);
  const loading = ref(false);
  const error = ref<string | null>(null);

  const isAuthenticated = computed(() => authService.isAuthenticated());
  const displayName = computed(() => user.value?.username || user.value?.email || '—');

  async function login(credentials: LoginCredentials) {
    loading.value = true;
    error.value = null;
    try {
      const tokens = await authService.login(credentials);
      authService.saveTokens(tokens);
      await fetchCurrentUser();
    } catch (e: any) {
      error.value = e.message || 'Login gagal';
      throw e;
    } finally {
      loading.value = false;
    }
  }

  async function register(credentials: RegisterCredentials) {
    loading.value = true;
    error.value = null;
    try {
      await authService.register(credentials);
      // Auto-login after register
      await login({ username: credentials.username, password: credentials.password });
    } catch (e: any) {
      error.value = e.message || 'Registrasi gagal';
      throw e;
    } finally {
      loading.value = false;
    }
  }

  async function fetchCurrentUser() {
    try {
      user.value = await authService.getCurrentUser();
    } catch {
      user.value = null;
    }
  }

  async function logout() {
    try {
      await authService.logout();
    } catch {
      // Still clear tokens on failure
      authService.clearTokens();
    }
    user.value = null;
  }

  async function init() {
    if (authService.isAuthenticated()) {
      await fetchCurrentUser();
    }
  }

  return {
    user,
    loading,
    error,
    isAuthenticated,
    displayName,
    login,
    register,
    logout,
    fetchCurrentUser,
    init,
  };
});
