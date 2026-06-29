<!--
Tujuan: Komponen kartu dasar yang dapat digunakan kembali untuk membungkus elemen UI.
Masalah: Dibutuhkan konsistensi visual dalam menampilkan panel-panel di seluruh dashboard.
Solusi: Container dengan styling border, shadow, dan hover effect yang seragam, serta dukungan opsional untuk judul dan aksi.
-->
<script setup lang="ts">
/**
 * BaseCard Component
 * ==================
 * Reusable card/panel container with optional title and actions slot.
 */
defineProps<{
  title?: string;
}>();

defineSlots<{
  default(): void;
  actions(): void;
}>();
</script>

<template>
  <div 
    class="bg-canvas-surface border border-border-default rounded-lg shadow-sm 
           overflow-hidden flex flex-col h-full transition-all duration-200 
           hover:border-status-info/30"
  >
    
    <div 
      v-if="$slots.header || title" 
      class="px-3 py-2 border-b border-border-default 
             flex items-center justify-between bg-black/10"
    >
      <h3 class="text-content-primary font-semibold tracking-wide text-sm uppercase">
        {{ title }}
      </h3>
      <div class="text-content-secondary text-sm">
        <slot name="actions"></slot>
      </div>
    </div>

    <div class="p-3 flex-1 min-h-0 overflow-hidden relative">
      <slot></slot> 
    </div>

  </div>
</template>

