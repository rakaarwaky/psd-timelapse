<script setup lang="ts">
import { computed } from 'vue';
import { useRouter } from 'vue-router';
import { useRenderStore } from '../stores/renderStore';

const router = useRouter();
const renderStore = useRenderStore();

const hasRenders = computed(() => renderStore.jobHistory.length > 0);
const recentJobs = computed(() => renderStore.jobHistory.slice(0, 3));
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-3xl font-bold tracking-tight text-white mb-2">Welcome Back</h1>
        <p class="text-[var(--color-text-normal)]">Convert your PSD designs into beautiful timelapses effortlessly.</p>
      </div>
      
      <button 
        @click="router.push('/render')"
        class="bg-[var(--color-primary)] hover:bg-[#258aef] text-white px-6 py-3 rounded-md font-medium shadow-lg transition-colors flex items-center gap-2"
      >
        <span class="material-symbols-outlined">add</span>
        New Render
      </button>
    </div>

    <!-- Stats grid -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div class="card p-6 flex flex-col justify-center items-center text-center">
        <div class="w-12 h-12 rounded-full bg-blue-500/20 text-blue-400 flex items-center justify-center mb-4">
          <span class="material-symbols-outlined">dataset</span>
        </div>
        <h3 class="text-2xl font-bold text-white">{{ renderStore.jobHistory.length }}</h3>
        <p class="text-sm text-[var(--color-text-normal)] mt-1">Total Renders</p>
      </div>
      
      <div class="card p-6 flex flex-col justify-center items-center text-center">
        <div class="w-12 h-12 rounded-full bg-green-500/20 text-green-400 flex items-center justify-center mb-4">
          <span class="material-symbols-outlined">check_circle</span>
        </div>
        <h3 class="text-2xl font-bold text-white">{{ renderStore.jobHistory.filter((j: any) => j.status === 'completed').length }}</h3>
        <p class="text-sm text-[var(--color-text-normal)] mt-1">Successful</p>
      </div>

      <div class="card p-6 flex flex-col justify-center items-center text-center">
        <div class="w-12 h-12 rounded-full bg-orange-500/20 text-orange-400 flex items-center justify-center mb-4">
          <span class="material-symbols-outlined">timer</span>
        </div>
        <h3 class="text-2xl font-bold text-white">1m 20s</h3>
        <p class="text-sm text-[var(--color-text-normal)] mt-1">Avg. Render Time</p>
      </div>
    </div>

    <!-- Recent Renders -->
    <div class="mt-12">
      <div class="flex items-center justify-between mb-6">
        <h2 class="text-xl font-semibold text-white">Recent Renders</h2>
        <button 
          v-if="hasRenders"
          @click="router.push('/history')" 
          class="text-sm text-[var(--color-primary)] hover:underline"
        >
          View all
        </button>
      </div>

      <div v-if="!hasRenders" class="card border-dashed border-2 bg-transparent border-[#3e3e3e] py-16 flex flex-col items-center justify-center text-center">
        <div class="w-16 h-16 rounded-full bg-[#2a2a2a] flex items-center justify-center mb-4">
          <span class="material-symbols-outlined text-[32px] text-[#555]">videocam_off</span>
        </div>
        <h3 class="text-lg font-medium text-white mb-2">No renders yet</h3>
        <p class="text-[#888] max-w-sm mx-auto mb-6">You haven't rendered any PSDs yet. Get started by creating your first timelapse.</p>
        <button 
          @click="router.push('/render')" 
          class="bg-[#333] hover:bg-[#444] text-white px-5 py-2 rounded transition-colors"
        >
          Start Rendering
        </button>
      </div>

      <div v-else class="space-y-4">
        <div v-for="(job, idx) in recentJobs" :key="idx" class="card flex items-center justify-between p-4 hover:border-[#666] transition-colors cursor-pointer" @click="router.push(`/history`)">
          <div class="flex items-center gap-4">
            <div class="w-12 h-12 rounded bg-[#333] flex items-center justify-center text-[#888]">
              <span class="material-symbols-outlined">movie</span>
            </div>
            <div>
              <h4 class="font-medium text-white">{{ job.psd_path.split('/').pop() || 'Unknown PSD' }}</h4>
              <p class="text-xs text-[#888]">{{ new Date(job.created_at).toLocaleString() }}</p>
            </div>
          </div>
          
          <div class="px-3 py-1 rounded-full text-xs font-medium" 
            :class="{
              'bg-blue-500/10 text-blue-400': job.status === 'processing',
              'bg-green-500/10 text-green-400': job.status === 'completed',
              'bg-red-500/10 text-red-400': job.status === 'failed',
              'bg-zinc-500/10 text-zinc-400': job.status === 'queued'
            }">
            {{ job.status.toUpperCase() }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
