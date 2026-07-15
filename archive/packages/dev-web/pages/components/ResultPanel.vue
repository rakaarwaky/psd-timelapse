<script setup lang="ts">
/**
 * ResultPanel — Completed Render Results with Video Preview
 * ==========================================================
 * Tujuan: Tampilkan video preview dan download links untuk render yang selesai.
 * Masalah: Tidak ada video player, hanya metadata.
 * Solusi: Integrated VideoPreview + typed services + skeleton + error state.
 */
import { ref, onMounted } from 'vue';
import { NCard, NButton, NEmpty, NTag, NText } from 'naive-ui';
import type { RenderJob } from '@/shared/api/services';
import VideoPreview from './VideoPreview.vue';

interface FinishedJob extends RenderJob {
  download_url?: string;
  video_file_uri?: string;
}

const results = ref<FinishedJob[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);

async function fetchResults() {
  loading.value = true;
  error.value = null;
  try {
    const { projectService } = await import('@/shared/api/services');
    const allJobs = await projectService.listProjects();
    results.value = allJobs
      .filter((j: any) => j.status === 'completed' || j.status === 'finished')
      .map((j: any) => ({
        ...j,
        id: j.id.toString(),
        status: 'completed',
        download_url: `/api/jobs/${j.id}/download`,
        video_file_uri: `/api/jobs/${j.id}/download`,
      }));
  } catch (e: any) {
    error.value = e.message || 'Gagal memuat hasil render';
  } finally {
    loading.value = false;
  }
}

function getVideoUrl(job: FinishedJob): string | undefined {
  return `/api/jobs/${job.id}/download`;
}

function formatDate(dt: string) {
  try { return new Date(dt).toLocaleString('id-ID'); }
  catch { return dt; }
}

defineExpose({ fetchResults });
onMounted(fetchResults);
</script>

<template>
  <n-card title="🎬 Hasil Render" :bordered="false" class="result-panel">
    <template #header-extra>
      <n-button quaternary size="small" @click="fetchResults" :loading="loading">🔄 Refresh</n-button>
    </template>

    <!-- Loading -->
    <div v-if="loading && results.length === 0" class="space-y-3">
      <div v-for="i in 2" :key="i" class="skeleton-pulse h-48 rounded-lg"></div>
    </div>

    <!-- Error -->
    <div v-else-if="error" class="text-center py-8">
      <div class="text-rose-400 text-2xl mb-2">⚠️</div>
      <p class="text-sm text-rose-300">{{ error }}</p>
      <n-button size="small" secondary type="error" class="mt-3" @click="fetchResults">🔄 Coba Lagi</n-button>
    </div>

    <!-- Empty -->
    <n-empty v-else-if="results.length === 0" description="Belum ada render yang selesai">
      <template #extra>
        <n-text depth="3" class="text-xs">Upload PSD dan jalankan render untuk melihat hasil di sini.</n-text>
      </template>
    </n-empty>

    <!-- Results with Video Preview -->
    <div v-else class="space-y-4">
      <div v-for="job in results" :key="job.id"
           class="bg-black/20 border border-[#1e2030] rounded-xl overflow-hidden hover:border-indigo-500/30 transition-colors">

        <!-- Video Player -->
        <VideoPreview
          v-if="getVideoUrl(job)"
          :src="getVideoUrl(job)!"
          :title="job.project_name || `Render #${job.id}`"
          :download-url="getVideoUrl(job)"
        />

        <!-- Job Info -->
        <div class="p-4">
          <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
              <n-tag size="tiny" type="success" :bordered="false">✅ Selesai</n-tag>
              <span class="text-sm font-semibold text-slate-200">{{ job.project_name || `Job #${job.id}` }}</span>
            </div>
            <span class="text-[10px] text-slate-500 font-mono">{{ formatDate(job.updated_at) }}</span>
          </div>

          <div class="flex items-center gap-4 text-[10px] font-mono text-slate-500">
            <span>ID: <span class="text-indigo-400">#{{ job.id }}</span></span>
            <span>Progress: <span class="text-emerald-400">100%</span></span>
          </div>

          <!-- Download button for jobs without video URL -->
          <div v-if="!getVideoUrl(job)" class="mt-3">
            <n-button size="small" type="info" secondary disabled>
              ⏳ Video belum tersedia
            </n-button>
          </div>
        </div>
      </div>
    </div>
  </n-card>
</template>

<style scoped>
.result-panel {
  background: rgba(20, 22, 30, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
}
</style>
