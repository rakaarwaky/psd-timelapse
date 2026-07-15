<script setup lang="ts">
/**
 * SettingsPage — Application Configuration
 * ===========================================
 * Tujuan: Tampilkan konfigurasi aplikasi dan environment.
 * Masalah: Inline di MissionControl.vue (L362-L414).
 * Solusi: Extracted page dengan typed systemService.
 */
import { ref, onMounted } from 'vue';
import { NIcon, NTag } from 'naive-ui';
import {
  SettingsOutline,
  ServerOutline,
  FolderOpenOutline,
  FilmOutline,
  ShieldCheckmarkOutline,
} from '@vicons/ionicons5';
import { systemService } from '@/shared/api/services';

const appSettings = ref<any>({
  environment: 'unknown', debug: false,
  db_driver: '—', db_host: '—', db_name: '—',
  max_concurrent_jobs: '—', jwt_access_expire: '—', jwt_refresh_expire: '—',
  version: '—', service: '—',
});

onMounted(async () => {
  try {
    const health: any = await systemService.getHealth();
    if (health) {
      appSettings.value = {
        environment: health.environment || 'production',
        debug: health.debug || false,
        db_driver: health.db_driver || 'SQLite',
        db_host: health.db_host || 'localhost',
        db_name: health.db_name || 'psd_timelapse.db',
        max_concurrent_jobs: health.max_jobs || 2,
        jwt_access_expire: 30,
        jwt_refresh_expire: 7,
        version: health.version || '1.0.0',
        service: health.service || 'PsdTimelapse AES Engine',
      };
    }
  } catch { /* silent */ }
});
</script>

<template>
  <div class="p-6 space-y-4">
    <div class="text-sm text-slate-400 mb-2">Application configuration and environment</div>

    <!-- General -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
        <n-icon size="12" class="text-indigo-400"><SettingsOutline /></n-icon> General
      </h3>
      <div class="space-y-3 text-xs">
        <div class="flex justify-between items-center"><span class="text-slate-400">Application Name</span><span class="font-mono text-slate-200">{{ appSettings.service }}</span></div>
        <div class="flex justify-between items-center"><span class="text-slate-400">Version</span><span class="font-mono text-slate-200">{{ appSettings.version }}</span></div>
        <div class="flex justify-between items-center"><span class="text-slate-400">Environment</span><n-tag size="tiny" type="info" :bordered="false">{{ appSettings.environment }}</n-tag></div>
        <div class="flex justify-between items-center"><span class="text-slate-400">Debug Mode</span><n-tag size="tiny" :type="appSettings.debug ? 'warning' : 'success'" :bordered="false">{{ appSettings.debug ? 'ON' : 'OFF' }}</n-tag></div>
      </div>
    </div>

    <!-- Database -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
        <n-icon size="12" class="text-cyan-400"><ServerOutline /></n-icon> Database
      </h3>
      <div class="space-y-3 text-xs">
        <div class="flex justify-between"><span class="text-slate-400">Driver</span><span class="font-mono text-slate-200">{{ appSettings.db_driver }}</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Host</span><span class="font-mono text-slate-200">{{ appSettings.db_host }}</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Database</span><span class="font-mono text-slate-200">{{ appSettings.db_name }}</span></div>
        <div class="flex justify-between items-center"><span class="text-slate-400">Connection Pool</span><n-tag size="tiny" type="success" :bordered="false">Healthy</n-tag></div>
      </div>
    </div>

    <!-- Storage -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
        <n-icon size="12" class="text-amber-400"><FolderOpenOutline /></n-icon> Storage
      </h3>
      <div class="space-y-3 text-xs">
        <div class="flex justify-between"><span class="text-slate-400">Upload Directory</span><span class="font-mono text-slate-200">storage/uploads</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Render Output</span><span class="font-mono text-slate-200">storage/renders</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Media Directory</span><span class="font-mono text-slate-200">media/</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Max Upload Size</span><span class="font-mono text-slate-200">500 MB</span></div>
      </div>
    </div>

    <!-- Render Engine -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
        <n-icon size="12" class="text-purple-400"><FilmOutline /></n-icon> Render Engine
      </h3>
      <div class="space-y-3 text-xs">
        <div class="flex justify-between"><span class="text-slate-400">Default Resolution</span><span class="font-mono text-slate-200">1080 × 1920</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Default FPS</span><span class="font-mono text-slate-200">30</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Default Strategy</span><span class="font-mono text-indigo-400">STAGGERED</span></div>
        <div class="flex justify-between items-center"><span class="text-slate-400">GPU Acceleration</span><n-tag size="tiny" type="default" :bordered="false">Disabled</n-tag></div>
        <div class="flex justify-between"><span class="text-slate-400">Max Concurrent Jobs</span><span class="font-mono text-slate-200">{{ appSettings.max_concurrent_jobs }}</span></div>
      </div>
    </div>

    <!-- Security -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
        <n-icon size="12" class="text-rose-400"><ShieldCheckmarkOutline /></n-icon> Security
      </h3>
      <div class="space-y-3 text-xs">
        <div class="flex justify-between"><span class="text-slate-400">JWT Access Token Expiry</span><span class="font-mono text-slate-200">{{ appSettings.jwt_access_expire }} min</span></div>
        <div class="flex justify-between"><span class="text-slate-400">JWT Refresh Token Expiry</span><span class="font-mono text-slate-200">{{ appSettings.jwt_refresh_expire }} days</span></div>
        <div class="flex justify-between items-center"><span class="text-slate-400">CORS</span><n-tag size="tiny" type="success" :bordered="false">Enabled</n-tag></div>
      </div>
    </div>
  </div>
</template>
