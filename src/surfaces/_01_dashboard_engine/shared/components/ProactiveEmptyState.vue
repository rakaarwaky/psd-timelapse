<!--
Tujuan: Menampilkan feedback visual saat data kosong dan mengarahkan pengguna untuk mengambil tindakan.
Masalah: Halaman atau bagian yang kosong tanpa data dapat membingungkan pengguna baru.
Solusi: Tampilan dengan ilustrasi, pesan deskriptif, dan tombol aksi (Call to Action) yang menonjol untuk memulai proses.
-->
<script setup lang="ts">
import { NIcon } from 'naive-ui';
import { Play } from '@vicons/ionicons5';

defineProps<{ title?: string; description?: string; actionLabel?: string }>();
defineEmits(['action']);
</script>

<template>
  <div class="h-full flex flex-col items-center justify-center text-center p-10">
    <div class="relative mb-6">
      <div class="absolute inset-0 bg-status-info/20 rounded-full blur-xl animate-pulse"></div>
      <div class="relative w-20 h-20 bg-canvas-elevated rounded-full flex items-center justify-center border border-border-default z-10">
        <span class="text-4xl">🧹</span>
      </div>
    </div>

    <h3 class="text-xl font-semibold text-content-primary mb-2">{{ title || 'Code Quality Audit' }}</h3>
    <p class="text-content-secondary max-w-md mb-8">
      <slot name="description">{{ description || 'System ready to verify standards.' }}</slot>
    </p>

    <button 
      class="px-8 py-3 bg-status-info text-white font-bold rounded-full shadow-lg hover:brightness-110 transition-all flex items-center gap-2 animate-bounce cursor-pointer z-10" 
      @click="$emit('action')"
    >
      <n-icon size="20"><Play /></n-icon>
      {{ actionLabel || 'Start Audit' }}
    </button>
  </div>
</template>
