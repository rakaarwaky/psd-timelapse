<script setup lang="ts">
import StatusBadge from './StatusBadge.vue';

defineProps<{
  job: any;
}>();

defineEmits<{
  (e: 'click-card', job: any): void
}>();
</script>

<template>
  <div 
    class="card flex flex-col sm:flex-row sm:items-center justify-between p-4 hover:border-[#666] transition-colors cursor-pointer gap-4 group" 
    @click="$emit('click-card', job)"
  >
    <div class="flex items-start sm:items-center gap-4">
      <div class="w-12 h-12 rounded bg-[#333] flex items-center justify-center text-[var(--color-primary)] shrink-0">
        <span class="material-symbols-outlined">movie</span>
      </div>
      <div>
        <h4 class="font-medium text-white group-hover:text-[var(--color-primary)] transition-colors truncate max-w-[200px] sm:max-w-xs md:max-w-sm">
          {{ job.psd_path?.split('/').pop() || 'Unknown PSD' }}
        </h4>
        <div class="flex items-center gap-2 mt-1">
          <p class="text-xs text-[#888]">{{ new Date(job.created_at).toLocaleString() }}</p>
          <span class="text-[#555] text-xs">&bull;</span>
          <p class="text-xs text-[#888]">{{ job.render_config?.strategy || 'default' }} fps:{{ job.render_config?.fps || 30 }}</p>
        </div>
      </div>
    </div>
    
    <div class="flex items-center justify-between sm:justify-end gap-6 sm:w-auto w-full">
      <StatusBadge :status="job.status" />
      <span class="material-symbols-outlined text-[#555] group-hover:text-white transition-colors">chevron_right</span>
    </div>
  </div>
</template>
