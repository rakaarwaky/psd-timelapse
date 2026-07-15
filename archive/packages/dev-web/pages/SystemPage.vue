<script setup lang="ts">
/**
 * SystemPage — Health, Readiness, Telemetry & Audits
 * ====================================================
 * Purpose: System monitoring dashboard.
 * Problem: Inline in MissionControl.vue (L230-L301).
 * Solution: Extracted page with typed systemService.
 */
import { ref, onMounted } from 'vue';
import { NIcon, NTag, NButton } from 'naive-ui';
import {
  PulseOutline,
  ShieldCheckmarkOutline,
  BarChartOutline,
  CheckmarkCircleOutline,
} from '@vicons/ionicons5';
import { systemService } from '@/shared/api/services';
const healthData = ref<any>(null);
const readinessData = ref<any>(null);
const telemetryData = ref<Record<string, any>>({});

const sysMetrics = ref({ cpu: 0, mem: '—', disk: 0 });
const loading = ref(true);

onMounted(async () => {
  try {
    // Health
    const health: any = await systemService.getHealth();
    healthData.value = health;
    if (health) {
      sysMetrics.value = {
        cpu: health.cpu_percent ?? 0,
        mem: health.memory_mb ? `${Math.round(health.memory_mb)}MB` : '—',
        disk: health.disk_percent ?? 0,
      };
    }
  } catch { /* silent */ }

  try {
    readinessData.value = await systemService.getReadiness();
  } catch { /* silent */ }

  try {
    telemetryData.value = await systemService.getTelemetry() as Record<string, any>;
  } catch { /* silent */ }

  loading.value = false;
});
</script>

<template>
  <div class="p-6 space-y-4">
    <!-- Health + Readiness -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
        <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
          <n-icon size="12" class="text-emerald-400"><PulseOutline /></n-icon> Health Check
        </h3>
        <div class="space-y-2 text-xs">
          <div class="flex justify-between items-center"><span class="text-slate-400">Status</span>
            <n-tag size="tiny" :type="healthData?.status === 'online' ? 'success' : 'error'" :bordered="false">
              {{ healthData?.status === 'online' ? 'Online' : healthData ? 'Degraded' : 'Unknown' }}
            </n-tag>
          </div>
          <div class="flex justify-between"><span class="text-slate-400">Service</span><span class="font-mono text-slate-200">{{ healthData?.service || '—' }}</span></div>
          <div class="flex justify-between"><span class="text-slate-400">Version</span><span class="font-mono text-slate-200">{{ healthData?.version || '—' }}</span></div>
          <div class="flex justify-between"><span class="text-slate-400">DB Initialized</span>
            <span class="font-mono" :class="healthData?.db_initialized ? 'text-emerald-400' : 'text-rose-400'">{{ healthData?.db_initialized ?? '—' }}</span>
          </div>
          <div class="flex justify-between"><span class="text-slate-400">CPU</span><span class="font-mono text-indigo-400">{{ sysMetrics.cpu }}%</span></div>
          <div class="flex justify-between"><span class="text-slate-400">Memory</span><span class="font-mono text-cyan-400">{{ sysMetrics.mem }}</span></div>
          <div class="flex justify-between"><span class="text-slate-400">Disk</span><span class="font-mono text-amber-400">{{ sysMetrics.disk }}%</span></div>
        </div>
      </div>

      <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
        <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
          <n-icon size="12" class="text-cyan-400"><ShieldCheckmarkOutline /></n-icon> Readiness Probe
        </h3>
        <div class="space-y-2 text-xs" v-if="readinessData">
          <div v-for="(val, key) in readinessData" :key="key" class="flex justify-between items-center">
            <span class="text-slate-400 capitalize">{{ key }}</span>
            <n-tag size="tiny" :type="val === true || val === 'ready' || val === 'ok' ? 'success' : 'error'" :bordered="false">
              {{ val === true || val === 'ready' || val === 'ok' ? 'Ready' : String(val) }}
            </n-tag>
          </div>
        </div>
        <div v-else class="text-xs text-slate-600 italic">Readiness data unavailable.</div>
      </div>
    </div>

    <!-- Telemetry -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
        <n-icon size="12" class="text-indigo-400"><BarChartOutline /></n-icon> Telemetry Metrics
      </h3>
      <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div v-for="(val, key) in telemetryData" :key="key" class="bg-black/30 border border-cosmos-panel rounded-lg p-3">
          <div class="text-[9px] text-slate-500 uppercase truncate">{{ key }}</div>
          <div class="text-sm font-mono font-bold text-slate-200 mt-1">{{ val }}</div>
        </div>
      </div>
    </div>

    <!-- Preflight -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
          <n-icon size="12" class="text-purple-400"><CheckmarkCircleOutline /></n-icon> Preflight Checks
        </h3>
        <n-button size="tiny" type="info" secondary>Run Preflight</n-button>
      </div>
      <div class="space-y-2 text-xs">
        <div class="flex items-center gap-3 bg-black/20 p-2.5 rounded border border-cosmos-panel">
          <n-icon size="14" class="text-emerald-400"><CheckmarkCircleOutline /></n-icon>
          <span class="text-slate-300 flex-1">Infrastructure initialized</span>
          <span class="text-slate-500 font-mono">OK</span>
        </div>
        <div class="flex items-center gap-3 bg-black/20 p-2.5 rounded border border-cosmos-panel">
          <n-icon size="14" class="text-emerald-400"><CheckmarkCircleOutline /></n-icon>
          <span class="text-slate-300 flex-1">Capabilities wired</span>
          <span class="text-slate-500 font-mono">OK</span>
        </div>
      </div>
    </div>
  </div>
</template>
