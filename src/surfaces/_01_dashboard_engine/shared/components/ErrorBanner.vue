<script setup lang="ts">
/**
 * ErrorBanner — Reusable Error State with Retry
 * ===============================================
 * Tujuan: Konsisten error display across all pages.
 */
defineProps<{
  message?: string;
  detail?: string;
  retryLabel?: string;
}>();

defineEmits(['retry']);
</script>

<template>
  <div class="bg-rose-500/5 border border-rose-500/20 rounded-xl p-6 text-center">
    <div class="text-rose-400 text-3xl mb-2">⚠️</div>
    <h3 class="text-sm font-bold text-rose-300 mb-1">{{ message || 'Terjadi Kesalahan' }}</h3>
    <p class="text-xs text-slate-500 mb-4">{{ detail || 'Tidak dapat memuat data. Periksa koneksi Anda.' }}</p>
    <button
      @click="$emit('retry')"
      class="px-4 py-2 bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 rounded-lg text-xs font-semibold text-rose-300 transition-colors cursor-pointer"
    >
      {{ retryLabel || '🔄 Coba Lagi' }}
    </button>
  </div>
</template>
