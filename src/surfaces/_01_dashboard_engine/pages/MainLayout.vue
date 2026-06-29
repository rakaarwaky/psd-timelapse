<script setup lang="ts">
/**
 * MainLayout — Dashboard Layout Shell
 * =====================================
 * Tujuan: Layout wrapper untuk semua halaman dashboard (sidebar + topbar + router-view).
 * Masalah: MissionControl.vue monolitik 647 baris dengan 8 halaman inline.
 * Solusi: Layout shell yang reusable, content di-render via <router-view>.
 */
import { ref, computed, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { NIcon } from 'naive-ui';
import { useAuthStore } from '@/stores/authStore';
import { systemService } from '@/shared/api/services';
import {
  LayersOutline,
  GridOutline,
  FolderOpenOutline,
  ImagesOutline,
  FilmOutline,
  PeopleOutline,
  SettingsOutline,
  BookOutline,
  HardwareChipOutline,
  ServerOutline,
  LogOutOutline,
} from '@vicons/ionicons5';

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();

const pages = [
  { id: 'dashboard', label: 'Dashboard', icon: GridOutline, path: '/dashboard' },
  { id: 'projects', label: 'Projects', icon: FolderOpenOutline, path: '/projects' },
  { id: 'media', label: 'Media', icon: ImagesOutline, path: '/media' },
  { id: 'rendering', label: 'Rendering', icon: FilmOutline, path: '/rendering' },
  { id: 'users', label: 'Users & Roles', icon: PeopleOutline, path: '/users' },
  { id: 'system', label: 'System', icon: SettingsOutline, path: '/system' },
  { id: 'settings', label: 'Settings', icon: SettingsOutline, path: '/settings' },
  { id: 'api-reference', label: 'API Reference', icon: BookOutline, path: '/api-reference' },
];

const activePage = computed(() => {
  const path = route.path.replace('/', '');
  return path || 'dashboard';
});

const activePageObj = computed(() => pages.find(p => p.id === activePage.value));

const sysMetrics = ref({ cpu: 0, mem: '—', disk: 0 });

function navigateTo(page: typeof pages[0]) {
  router.push(page.path);
}

async function handleLogout() {
  await authStore.logout();
  router.push('/login');
}

onMounted(async () => {
  await authStore.init();
  try {
    const health: any = await systemService.getHealth();
    if (health) {
      sysMetrics.value = {
        cpu: health.cpu_percent ?? 0,
        mem: health.memory_mb ? `${Math.round(health.memory_mb)}MB` : '—',
        disk: health.disk_percent ?? 0,
      };
    }
  } catch {
    // Silent — system metrics are optional
  }
});
</script>

<template>
  <div class="h-full w-full flex overflow-hidden bg-[#0a0c10] font-sans text-slate-200">

    <!-- ════════════════════════════════════ -->
    <!--  SIDEBAR NAVIGATION                 -->
    <!-- ════════════════════════════════════ -->
    <aside class="w-56 shrink-0 bg-cosmos-bg border-r border-cosmos-panel flex flex-col z-20">
      <!-- Brand -->
      <div class="h-12 flex items-center gap-2.5 px-5 border-b border-cosmos-panel shrink-0">
        <n-icon size="18" class="text-indigo-400"><LayersOutline /></n-icon>
        <span class="font-extrabold text-transparent bg-clip-text bg-linear-to-r from-indigo-400 to-cyan-400 tracking-wide text-sm">DEVCENTER</span>
      </div>

      <!-- Nav Items -->
      <nav class="flex-1 overflow-y-auto py-3 px-2 space-y-0.5 custom-scrollbar">
        <button
          v-for="page in pages"
          :key="page.id"
          @click="navigateTo(page)"
          :class="[
            'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-semibold transition-all duration-150 group',
            activePage === page.id
              ? 'bg-indigo-500/15 text-indigo-300 shadow-[inset_3px_0_0_0_rgba(99,102,241,1)]'
              : 'text-slate-400 hover:bg-cosmos-panel hover:text-slate-200'
          ]"
        >
          <n-icon size="18" class="transition-transform group-hover:scale-110"><component :is="page.icon" /></n-icon>
          {{ page.label }}
        </button>
      </nav>

      <!-- User & System Status -->
      <div class="px-4 py-3 border-t border-cosmos-panel shrink-0 space-y-2">
        <div class="flex items-center gap-2 text-xs text-slate-400">
          <div class="w-6 h-6 bg-indigo-500/20 rounded-full flex items-center justify-center text-indigo-400 text-[10px] font-bold">
            {{ authStore.displayName[0]?.toUpperCase() || '?' }}
          </div>
          <span class="truncate flex-1">{{ authStore.displayName }}</span>
          <button @click="handleLogout" class="text-slate-500 hover:text-rose-400 transition-colors" title="Logout">
            <n-icon size="14"><LogOutOutline /></n-icon>
          </button>
        </div>
        <div class="flex items-center gap-2">
          <span class="relative flex h-2 w-2"><span class="animate-ping absolute h-full w-full rounded-full bg-emerald-400 opacity-75"></span><span class="relative rounded-full h-2 w-2 bg-emerald-500"></span></span>
          <span class="text-[10px] font-mono text-slate-500">SYS.ONLINE</span>
        </div>
      </div>
    </aside>

    <!-- ════════════════════════════════════ -->
    <!--  MAIN CONTENT AREA                  -->
    <!-- ════════════════════════════════════ -->
    <main class="flex-1 flex flex-col min-w-0 overflow-hidden">

      <!-- Top Bar -->
      <header class="h-12 flex items-center justify-between px-6 border-b border-cosmos-panel bg-cosmos-bg/90 backdrop-blur shrink-0 z-10">
        <div class="flex items-center gap-2">
          <h1 class="text-lg font-bold text-slate-100 capitalize tracking-wide">{{ activePageObj?.label || 'Dashboard' }}</h1>
          <span class="text-[10px] text-slate-600 font-mono">/ {{ activePage }}</span>
        </div>
        <div class="flex items-center gap-3 text-[10px] font-mono text-slate-500">
          <span><n-icon size="12"><HardwareChipOutline /></n-icon> CPU {{ sysMetrics.cpu }}%</span>
          <span class="text-cosmos-panel">│</span>
          <span><n-icon size="12"><ServerOutline /></n-icon> MEM {{ sysMetrics.mem }}</span>
        </div>
      </header>

      <!-- Page Content (Router View with Transition) -->
      <div class="flex-1 overflow-y-auto custom-scrollbar bg-[#0b0c10]">
        <router-view v-slot="{ Component }">
          <transition name="neuro-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </main>
  </div>
</template>

<style scoped>
.custom-scrollbar::-webkit-scrollbar { width: 5px; height: 5px; }
.custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 3px; }
.custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #334155; }
</style>
