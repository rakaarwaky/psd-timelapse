<script setup lang="ts">
/**
 * JobMonitor — Real-time Render Job Status (WebSocket + Polling Fallback)
 * ========================================================================
 * Tujuan: Monitor render jobs secara real-time.
 * Masalah: Hanya polling 3s, tidak ada WebSocket.
 * Solusi: socketStore.connectClient() + fallback polling + connection indicator.
 */
import { ref, onMounted, onUnmounted, computed, h, watch } from 'vue';
import { NCard, NDataTable, NTag, NProgress, NButton, NEmpty, NSpin, NIcon, useMessage } from 'naive-ui';
import { WifiOutline, SyncOutline } from '@vicons/ionicons5';
import type { DataTableColumns } from 'naive-ui';
import { useSocketStore } from '@/stores/socketStore';

interface RenderJob {
  id: string;
  project_name: string;
  status: 'QUEUED' | 'STARTED' | 'FINISHED' | 'FAILED';
  progress: number;
  created_at: string;
  updated_at: string;
  error_message?: string;
}

const emit = defineEmits<{
  (e: 'job-finished', jobId: string): void;
}>();

const message = useMessage();
const socketStore = useSocketStore();
const jobs = ref<RenderJob[]>([]);
const loading = ref(true);
const pollTimer = ref<ReturnType<typeof setInterval> | null>(null);
const notifiedJobs = ref<Set<string>>(new Set());
const connectionMode = ref<'ws' | 'polling'>('polling');

const statusMap: Record<string, { type: 'warning' | 'info' | 'success' | 'error'; label: string }> = {
  QUEUED: { type: 'warning', label: '⏳ Antrian' },
  STARTED: { type: 'info', label: '🔄 Proses' },
  FINISHED: { type: 'success', label: '✅ Selesai' },
  FAILED: { type: 'error', label: '❌ Gagal' },
};

const allFinished = computed(() =>
  jobs.value.length > 0 && jobs.value.every((j) => j.status === 'FINISHED' || j.status === 'FAILED')
);

const activeCount = computed(() => jobs.value.filter(j => j.status === 'STARTED').length);
const finishedCount = computed(() => jobs.value.filter(j => j.status === 'FINISHED').length);
const failedCount = computed(() => jobs.value.filter(j => j.status === 'FAILED').length);

const columns: DataTableColumns<RenderJob> = [
  { title: 'Project', key: 'project_name', width: 200, ellipsis: { tooltip: true } },
  {
    title: 'Status',
    key: 'status',
    width: 120,
    render: (row) => {
      const s = statusMap[row.status] || { type: 'default' as any, label: row.status };
      return h(NTag, { type: s.type, size: 'small', round: true }, { default: () => s.label });
    },
  },
  {
    title: 'Progress',
    key: 'progress',
    width: 180,
    render: (row) =>
      h(NProgress, {
        type: 'line',
        percentage: Math.round(row.progress),
        indicatorPlacement: 'inside',
        processing: row.status === 'STARTED',
        status: row.status === 'FAILED' ? 'error' : row.status === 'FINISHED' ? 'success' : 'default',
      }),
  },
  {
    title: 'Waktu',
    key: 'created_at',
    width: 160,
    render: (row) => new Date(row.created_at).toLocaleString('id-ID'),
  },
];

async function fetchJobs() {
  try {
    const { projectService } = await import('@/shared/api/services');
    const renderJobs = await projectService.getProjectRenders();

    jobs.value = renderJobs.map((job: any) => ({
      id: job.id.toString(),
      project_name: job.psd_file || `Project ${job.project_id}`,
      status: job.status === 'pending' ? 'QUEUED'
            : job.status === 'processing' ? 'STARTED'
            : job.status === 'completed' ? 'FINISHED'
            : job.status === 'failed' ? 'FAILED'
            : 'QUEUED',
      progress: job.progress,
      created_at: job.created_at,
      updated_at: job.updated_at,
      error_message: job.error_message,
    }));

    // Toast notifications for newly finished/failed jobs
    jobs.value.forEach((job) => {
      if (!notifiedJobs.value.has(job.id)) {
        if (job.status === 'FINISHED') {
          notifiedJobs.value.add(job.id);
          message.success(`🎬 Render "${job.project_name}" selesai!`, { duration: 5000 });
          emit('job-finished', job.id);
        } else if (job.status === 'FAILED') {
          notifiedJobs.value.add(job.id);
          message.error(`❌ Render "${job.project_name}" gagal: ${job.error_message || 'Unknown'}`, { duration: 8000 });
        }
      }
    });
  } catch {
    // Silently retry
  } finally {
    loading.value = false;
  }
}

// WebSocket — try to connect, fallback to polling
async function initConnection() {
  try {
    socketStore.connectToJobs();
    // Wait a bit to see if WS connects
    await new Promise(resolve => setTimeout(resolve, 1500));
    if (socketStore.isConnected) {
      connectionMode.value = 'ws';
    } else {
      throw new Error('WS not connected');
    }
  } catch {
    connectionMode.value = 'polling';
    startPolling();
  }
}

// Reactively sync local 'jobs' with socketStore.jobs
watch(() => socketStore.lastUpdate, () => {
  if (connectionMode.value === 'ws') {
    // Map the record from store to our reactive array
    // This provides instant updates for progress
    jobs.value = Object.values(socketStore.jobs).map((job: any) => ({
      id: job.id?.toString() || job.job_id?.toString() || '',
      project_name: job.project_name || job.psd_file || `Project ${job.project_id}`,
      status: (job.status === 'pending' || job.status === 'QUEUED' ? 'QUEUED'
            : job.status === 'processing' || job.status === 'STARTED' ? 'STARTED'
            : job.status === 'completed' || job.status === 'FINISHED' ? 'FINISHED'
            : job.status === 'failed' || job.status === 'FAILED' ? 'FAILED'
            : 'QUEUED') as 'QUEUED' | 'STARTED' | 'FINISHED' | 'FAILED',
      progress: job.progress,
      created_at: job.created_at,
      updated_at: job.updated_at,
      error_message: job.error_message || job.error,
    })).sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());

    // Toast notifications for newly finished/failed jobs
    jobs.value.forEach((job) => {
      if (!notifiedJobs.value.has(job.id)) {
        if (job.status === 'FINISHED') {
          notifiedJobs.value.add(job.id);
          message.success(`🎬 Render "${job.project_name}" selesai!`, { duration: 5000 });
          emit('job-finished', job.id);
        } else if (job.status === 'FAILED') {
          notifiedJobs.value.add(job.id);
          message.error(`❌ Render "${job.project_name}" gagal: ${job.error_message || 'Unknown'}`, { duration: 8000 });
        }
      }
    });
  }
});

// Watch WS disconnect → fallback to polling
watch(() => socketStore.isConnected, (connected) => {
  if (!connected && connectionMode.value === 'ws') {
    connectionMode.value = 'polling';
    startPolling();
  }
});

function startPolling() {
  fetchJobs();
  pollTimer.value = setInterval(() => {
    if (!allFinished.value) fetchJobs();
  }, 3000);
}

function stopPolling() {
  if (pollTimer.value) {
    clearInterval(pollTimer.value);
    pollTimer.value = null;
  }
}

onMounted(initConnection);
onUnmounted(() => {
  stopPolling();
  if (connectionMode.value === 'ws') socketStore.disconnect();
});
</script>

<template>
  <n-card title="📊 Monitor Render Jobs" :bordered="false" class="monitor-panel">
    <template #header-extra>
      <div class="flex items-center gap-3">
        <!-- Connection Mode Indicator -->
        <div class="flex items-center gap-1.5 text-[10px] font-mono px-2 py-1 rounded-full"
             :class="connectionMode === 'ws'
               ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
               : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'">
          <n-icon size="10"><component :is="connectionMode === 'ws' ? WifiOutline : SyncOutline" /></n-icon>
          {{ connectionMode === 'ws' ? '🟢 Real-time' : '🟡 Polling 3s' }}
        </div>

        <!-- Summary badges -->
        <div v-if="jobs.length > 0" class="flex items-center gap-2 text-[10px] font-mono">
          <span v-if="activeCount > 0" class="text-indigo-400">🔄 {{ activeCount }}</span>
          <span v-if="finishedCount > 0" class="text-emerald-400">✅ {{ finishedCount }}</span>
          <span v-if="failedCount > 0" class="text-rose-400">❌ {{ failedCount }}</span>
        </div>

        <n-button quaternary size="small" @click="fetchJobs" :loading="loading">🔄</n-button>
      </div>
    </template>

    <n-spin :show="loading && jobs.length === 0">
      <n-data-table
        v-if="jobs.length > 0"
        :columns="columns"
        :data="jobs"
        :bordered="false"
        size="small"
        :row-key="(row: RenderJob) => row.id"
        max-height="400"
      />
      <n-empty v-else description="Belum ada render job aktif" />
    </n-spin>
  </n-card>
</template>

<style scoped>
.monitor-panel {
  background: rgba(20, 22, 30, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
}
</style>
