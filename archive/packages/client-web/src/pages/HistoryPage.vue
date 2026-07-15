<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { toast } from 'vue-sonner';
import apiClient from '../adapters/driven/api_client/clientClient';
import { useRenderStore } from '../stores/renderStore';

const renderStore = useRenderStore();
const isLoading = ref(true);
const jobs = ref<any[]>([]);

async function fetchJobs() {
  isLoading.value = true;
  try {
    // Attempt to fetch from real API if implementable, otherwise fallback to store
    // This assumes the backend has an endpoint for jobs (which it does via jobs_router)
    const res = await fetch('http://localhost:8000/api/jobs');
    if (res.ok) {
      const data = await res.json();
      jobs.value = data;
      renderStore.jobHistory = data;
    } else {
      jobs.value = renderStore.jobHistory;
    }
  } catch (e) {
    jobs.value = renderStore.jobHistory; // fallback to local state
  } finally {
    isLoading.value = false;
  }
}

const getStatusClass = (status: string) => {
  switch(status.toLowerCase()) {
    case 'completed': return 'bg-green-500/10 text-green-400';
    case 'failed': return 'bg-red-500/10 text-red-400';
    case 'processing': return 'bg-blue-500/10 text-blue-400';
    default: return 'bg-zinc-500/10 text-zinc-400';
  }
};

onMounted(() => {
  fetchJobs();
});
</script>

<template>
  <div class="max-w-5xl mx-auto animate-in fade-in slide-in-from-bottom-4 duration-500">
    <div class="flex items-center justify-between mb-8">
      <div>
        <h1 class="text-3xl font-bold tracking-tight text-white mb-2">Job History</h1>
        <p class="text-[var(--color-text-normal)]">A history of all your rendered timelapses.</p>
      </div>
      <button @click="fetchJobs" class="ui-button bg-[#333] p-2 rounded flex items-center" :class="{ 'opacity-50': isLoading }">
        <span class="material-symbols-outlined" :class="{ 'animate-spin': isLoading }">refresh</span>
      </button>
    </div>

    <!-- Loading Skeleton -->
    <div v-if="isLoading && jobs.length === 0" class="space-y-4">
      <div v-for="i in 5" :key="i" class="card flex items-center justify-between h-20 p-4">
        <div class="flex items-center gap-4 w-full">
          <div class="skeleton-box w-12 h-12 rounded shrink-0"></div>
          <div class="space-y-2 flex-1">
            <div class="skeleton-box h-4 w-1/3 rounded"></div>
            <div class="skeleton-box h-3 w-1/4 rounded"></div>
          </div>
          <div class="skeleton-box h-6 w-20 rounded-full shrink-0"></div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else-if="jobs.length === 0" class="card border-dashed border-2 bg-transparent border-[#3e3e3e] py-20 flex flex-col items-center justify-center text-center">
      <div class="w-20 h-20 rounded-full bg-[#2a2a2a] flex items-center justify-center mb-6">
        <span class="material-symbols-outlined text-[40px] text-[#555]">history</span>
      </div>
      <h3 class="text-xl font-medium text-white mb-2">No history found</h3>
      <p class="text-[#888] max-w-sm mx-auto">Looks like you haven't rendered anything yet.</p>
    </div>

    <!-- Data Table / List -->
    <div v-else class="card p-0 overflow-hidden">
      <table class="w-full text-left border-collapse">
        <thead class="bg-[#222] border-b border-[var(--color-border-dark)]">
          <tr>
            <th class="py-3 px-4 font-medium text-xs text-[#888] uppercase tracking-wider">File</th>
            <th class="py-3 px-4 font-medium text-xs text-[#888] uppercase tracking-wider">Status</th>
            <th class="py-3 px-4 font-medium text-xs text-[#888] uppercase tracking-wider">Date</th>
            <th class="py-3 px-4 font-medium text-xs text-[#888] uppercase tracking-wider text-right">Actions</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-[var(--color-border-dark)]">
          <tr v-for="job in jobs" :key="job.id" class="hover:bg-white/5 transition-colors">
            <td class="py-3 px-4">
              <div class="font-medium text-white">{{ job.psd_path?.split('/').pop() || 'Unknown' }}</div>
              <div class="text-xs text-[#666] mt-0.5">{{ job.id }}</div>
            </td>
            <td class="py-3 px-4">
              <span class="px-2.5 py-1 rounded-full text-[11px] font-semibold tracking-wide" :class="getStatusClass(job.status || 'queued')">
                {{ (job.status || 'queued').toUpperCase() }}
              </span>
            </td>
            <td class="py-3 px-4 text-sm text-[#888]">
              {{ job.created_at ? new Date(job.created_at).toLocaleString() : 'N/A' }}
            </td>
            <td class="py-3 px-4 text-right">
              <button class="ui-button text-[#888] hover:text-white p-1" title="View Details">
                <span class="material-symbols-outlined text-[18px]">visibility</span>
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
