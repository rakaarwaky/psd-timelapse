<script setup lang="ts">
/**
 * UsersPage — User Management
 * =============================
 * Tujuan: Manajemen user accounts dan role assignments.
 * Masalah: Inline di MissionControl.vue (L304-L359).
 * Solusi: Extracted page dengan typed authService.
 */
import { ref, onMounted, computed } from 'vue';
import { NButton, NIcon, NTag } from 'naive-ui';
import { PersonAddOutline } from '@vicons/ionicons5';
import { authService } from '@/shared/api/services';

const users = ref<any[]>([]);
const loading = ref(true);

const adminCount = computed(() => users.value.filter(u => u.role === 'admin').length);
const userCount = computed(() => users.value.filter(u => u.role === 'user').length);

onMounted(async () => {
  try {
    const me = await authService.getCurrentUser();
    if (me && me.email) {
      users.value = [{ ...me, role: (me as any).role || 'admin', is_active: true, full_name: me.username }];
    }
  } catch {
    // Not authenticated
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <div class="p-6 space-y-4">
    <div class="flex items-center justify-between">
      <div class="text-sm text-slate-400">Manage user accounts and role assignments</div>
      <n-button type="primary" size="small">
        <template #icon><n-icon><PersonAddOutline /></n-icon></template>Add User
      </n-button>
    </div>

    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl overflow-hidden">
      <table class="w-full text-sm">
        <thead>
          <tr class="border-b border-cosmos-panel text-[10px] text-slate-500 uppercase tracking-widest">
            <th class="px-4 py-3 text-left">User</th>
            <th class="px-4 py-3 text-left">Email</th>
            <th class="px-4 py-3 text-left">Role</th>
            <th class="px-4 py-3 text-left">Status</th>
            <th class="px-4 py-3 text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="5" class="px-4 py-12 text-center text-slate-600 italic animate-pulse">Loading users...</td>
          </tr>
          <tr v-else-if="users.length === 0">
            <td colspan="5" class="px-4 py-12 text-center text-slate-600 italic">No registered users found.</td>
          </tr>
          <tr v-for="user in users" :key="user.user_id || user.email" class="border-b border-cosmos-panel/50 hover:bg-cosmos-panel/30 transition-colors">
            <td class="px-4 py-3">
              <div class="flex items-center gap-2.5">
                <div class="w-8 h-8 bg-indigo-500/20 rounded-full flex items-center justify-center text-indigo-400 text-xs font-bold">
                  {{ (user.full_name || user.email || '?')[0].toUpperCase() }}
                </div>
                <span class="font-semibold text-slate-200">{{ user.full_name || user.username || user.email }}</span>
              </div>
            </td>
            <td class="px-4 py-3 text-slate-400 font-mono text-xs">{{ user.email }}</td>
            <td class="px-4 py-3"><n-tag size="tiny" :type="user.role === 'admin' ? 'warning' : 'default'" :bordered="false">{{ user.role }}</n-tag></td>
            <td class="px-4 py-3"><n-tag size="tiny" :type="user.is_active ? 'success' : 'error'" :bordered="false">{{ user.is_active ? 'Active' : 'Inactive' }}</n-tag></td>
            <td class="px-4 py-3 text-right">
              <n-button size="tiny" quaternary type="info">Edit Role</n-button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Role Summary -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
        <div class="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Admin</div>
        <div class="text-xl font-bold font-mono text-amber-400">{{ adminCount }}</div>
      </div>
      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
        <div class="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Users</div>
        <div class="text-xl font-bold font-mono text-indigo-400">{{ userCount }}</div>
      </div>
      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
        <div class="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Total Accounts</div>
        <div class="text-xl font-bold font-mono text-slate-200">{{ users.length }}</div>
      </div>
    </div>
  </div>
</template>
