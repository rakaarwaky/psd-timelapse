<!--
Tujuan: Layout standar untuk halaman-halaman dalam sistem dengan struktur header dan viewport.
Masalah: Setiap halaman membutuhkan pondasi layout yang mendukung responsivitas dan pembatasan lebar konten.
Solusi: Komponen wrapper yang menyediakan slot header opsional dan container konten dengan max-width yang terpusat.
-->
<script setup lang="ts">
defineProps<{ noPadding?: boolean; disableScroll?: boolean }>();
</script>

<template>
  <div class="h-full flex flex-col overflow-hidden bg-canvas-base relative">
    <div v-if="$slots.header" class="shrink-0 border-b border-border-default bg-canvas-surface/50 backdrop-blur-sm z-10">
      <slot name="header"></slot>
    </div>
    <div class="flex-1 relative w-full"
         :class="[disableScroll ? 'overflow-hidden' : 'overflow-y-auto custom-scrollbar', { 'p-6 md:p-8': !noPadding }]">
      <div class="max-w-7xl mx-auto w-full h-full"><slot></slot></div>
    </div>
  </div>
</template>
