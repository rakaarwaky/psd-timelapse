<script setup lang="ts">
/**
 * DashboardPage — Overview & System Health
 * ==========================================
 * Tujuan: Halaman utama dashboard dengan stats, health, dan live logs.
 * Masalah: Inline di MissionControl.vue (L60-L112).
 * Solusi: Extracted sebagai standalone page component menggunakan typed services.
 */
import { ref, onMounted } from 'vue';
import { NIcon, NTag, NButton } from 'naive-ui';
import { PulseOutline, TerminalOutline } from '@vicons/ionicons5';
import { systemService, projectService, mediaService } from '@/shared/api/services';

const dashStats = ref([
  { label: 'Projects', value: '—', trend: 0 },
  { label: 'Media Files', value: '—', trend: 0 },
  { label: 'Render Jobs', value: '—', trend: 0 },
  { label: 'Uptime', value: '—', trend: 0 },
]);
const sysMetrics = ref({ cpu: 0, mem: '—', disk: 0 });
const logEntries = ref<{ ts: string; msg: string; type: string }[]>([]);
const loading = ref(true);
const hasError = ref(false);

const addLog = (msg: string, type = 'info') => {
  const now = new Date();
  const ts = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;
  logEntries.value.push({ ts, msg, type });
};

async function loadData() {
  loading.value = true;
  hasError.value = false;
  logEntries.value = [];
  addLog('[devcenter] Connecting to backend...', 'info');

  // System Health
  try {
    const health: any = await systemService.getHealth();
    if (health) {
      sysMetrics.value = {
        cpu: health.components?.system?.cpu_percent ?? 0,
        mem: health.components?.system?.memory_percent 
              ? `${Math.round(health.components.system.memory_percent)}%` 
              : '—',
        disk: health.components?.system?.disk_percent ?? 0,
      };
      const isOnline = health.status === 'ok' || health.status === 'healthy' || health.status === 'online';
      dashStats.value[3] = {
        label: 'Uptime',
        value: isOnline ? '100%' : 'DOWN',
        trend: isOnline ? 0.1 : -100,
      };
      const cpu = health.components?.system?.cpu_percent ?? 0;
      const mem = health.components?.system?.memory_percent ?? '?';
      addLog(`[system] Health: ${health.status || 'ok'} | CPU: ${cpu}% | MEM: ${mem}%`, 'info');
    }
  } catch {
    addLog('[system] Health endpoint UNREACHABLE', 'err');
    hasError.value = true;
  }

  // Projects/Jobs count
  try {
    const jobs = await projectService.listProjects();
    dashStats.value[0] = { label: 'Render Jobs', value: String(jobs.length), trend: jobs.length > 0 ? 3 : 0 };
    dashStats.value[2] = { label: 'Active Jobs', value: String(jobs.filter(j => j.status === 'started' || j.status === 'queued').length), trend: 0 };
    addLog(`[jobs] Loaded ${jobs.length} job(s)`, 'info');
  } catch (e: any) {
    addLog(`[jobs] Failed to load: ${e.message}`, 'warn');
  }

  // Media count
  try {
    const files = await mediaService.listFiles();
    dashStats.value[1] = { label: 'Media Files', value: String(files.length), trend: files.length > 0 ? 5 : 0 };
    addLog(`[media] Found ${files.length} file(s)`, 'info');
  } catch {
    addLog('[media] List endpoint failed', 'warn');
  }

  addLog('[devcenter] Dashboard ready.', 'info');
  loading.value = false;
}

onMounted(loadData);
</script>

<template>
  <div class="p-6 space-y-6">
    <!-- Loading Skeleton -->
    <div v-if="loading" class="space-y-4">
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div v-for="i in 4" :key="i" class="bg-[#12141c] border border-[#1e2030] rounded-xl p-4">
          <div class="skeleton-pulse h-3 w-16 mb-2"></div>
          <div class="skeleton-pulse h-7 w-12 mb-1"></div>
          <div class="skeleton-pulse h-2 w-10"></div>
        </div>
      </div>
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div class="skeleton-pulse h-48 rounded-xl"></div>
        <div class="skeleton-pulse h-48 rounded-xl"></div>
      </div>
    </div>

    <template v-else>
    <!-- Stats Row -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div v-for="s in dashStats" :key="s.label" class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4 hover:border-indigo-500/30 transition-colors">
        <div class="text-[10px] text-slate-500 uppercase tracking-wider mb-1">{{ s.label }}</div>
        <div class="text-2xl font-bold font-mono text-white">{{ s.value }}</div>
        <div :class="['text-[10px] font-mono mt-1', s.trend >= 0 ? 'text-emerald-400' : 'text-rose-400']">{{ s.trend >= 0 ? '+' : '' }}{{ s.trend }}%</div>
      </div>
    </div>

    <!-- Health & Logs -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <!-- System Health -->
      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-cosmos-panel flex items-center gap-2">
          <n-icon size="14" class="text-emerald-400"><PulseOutline /></n-icon>
          <span class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">System Health</span>
        </div>
        <div class="p-4 text-sm">
          <div class="flex items-center gap-3 mb-3">
            <span class="relative flex h-3 w-3"><span class="animate-ping absolute h-full w-full rounded-full bg-emerald-400 opacity-75"></span><span class="relative rounded-full h-3 w-3 bg-emerald-500"></span></span>
            <span class="text-emerald-400 font-bold">Online</span>
            <span class="text-slate-500 text-xs ml-auto font-mono">PsdTimelapse AES Engine v1.0.0</span>
          </div>
          <div class="grid grid-cols-3 gap-3 mt-3">
            <div class="bg-black/30 rounded-lg p-3 text-center border border-cosmos-panel">
              <div class="text-[9px] text-slate-500 uppercase">CPU</div>
              <div class="text-lg font-mono font-bold text-indigo-400">{{ sysMetrics.cpu }}%</div>
            </div>
            <div class="bg-black/30 rounded-lg p-3 text-center border border-cosmos-panel">
              <div class="text-[9px] text-slate-500 uppercase">Memory</div>
              <div class="text-lg font-mono font-bold text-cyan-400">{{ sysMetrics.mem }}</div>
            </div>
            <div class="bg-black/30 rounded-lg p-3 text-center border border-cosmos-panel">
              <div class="text-[9px] text-slate-500 uppercase">Disk</div>
              <div class="text-lg font-mono font-bold text-amber-400">{{ sysMetrics.disk }}%</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Live Logs -->
      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl overflow-hidden flex flex-col h-64">
        <div class="px-4 py-2.5 border-b border-cosmos-panel flex items-center justify-between shrink-0">
          <span class="text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2"><n-icon size="14" class="text-emerald-400"><TerminalOutline /></n-icon> Live Logs</span>
          <n-tag size="tiny" type="success" :bordered="false">● LIVE</n-tag>
        </div>
        <div class="flex-1 p-3 font-mono text-[11px] text-emerald-400/80 bg-black/40 overflow-y-auto custom-scrollbar leading-relaxed">
          <div v-for="(log, i) in logEntries" :key="i" :class="log.type === 'err' ? 'text-rose-400' : log.type === 'warn' ? 'text-amber-400' : ''">
            <span class="text-slate-600 mr-2">{{ log.ts }}</span>{{ log.msg }}
          </div>
          <div class="text-indigo-400 animate-pulse">▌</div>
        </div>
      </div>
    </div>

    <!-- Error Banner -->
    <div v-if="hasError && !loading" class="bg-rose-500/5 border border-rose-500/20 rounded-xl p-4 flex items-center gap-3">
      <span class="text-rose-400">⚠️</span>
      <span class="text-xs text-rose-300 flex-1">Beberapa data tidak dapat dimuat. Backend mungkin tidak aktif.</span>
      <n-button size="tiny" type="error" secondary @click="loadData">🔄 Retry</n-button>
    </div>

    </template>
  </div>
</template>

<style scoped>
.custom-scrollbar::-webkit-scrollbar { width: 5px; }
.custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 3px; }
</style>
