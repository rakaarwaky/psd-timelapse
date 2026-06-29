<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  status: string;
}>();

const config = computed(() => {
  switch(props.status?.toLowerCase()) {
    case 'completed': 
      return { class: 'bg-green-500/10 text-green-400 border-green-500/20', icon: 'check_circle' };
    case 'failed': 
      return { class: 'bg-red-500/10 text-red-400 border-red-500/20', icon: 'error' };
    case 'processing': 
    case 'started':
      return { class: 'bg-blue-500/10 text-blue-400 border-blue-500/20', icon: 'sync' };
    case 'queued':
      return { class: 'bg-orange-500/10 text-orange-400 border-orange-500/20', icon: 'pending' };
    default: 
      return { class: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/20', icon: 'help' };
  }
});
</script>

<template>
  <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-semibold tracking-wide uppercase shadow-sm" :class="config.class">
    <span class="material-symbols-outlined text-[14px]">{{ config.icon }}</span>
    {{ status || 'unknown' }}
  </div>
</template>
