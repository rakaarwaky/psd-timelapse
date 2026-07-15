<!--
Tujuan: Menyediakan container standar dengan header, toolbar, dan area konten yang konsisten.
Masalah: Komponen halaman membutuhkan pembungkus visual yang seragam dengan kontrol scrolling dan padding yang dapat dikonfigurasi.
Solusi: Komponen layout fleksibel menggunakan slot untuk header/toolbar dan props untuk mengatur padding serta scroll behavior.
-->
<script setup lang="ts">
defineProps<{ title?: string; subtitle?: string; noPadding?: boolean; disableScroll?: boolean }>();
defineSlots<{ default(): void; header(): void; toolbar(): void }>();
</script>

<template>
  <div class="h-full w-full flex flex-col rounded-2xl overflow-hidden bg-canvas-surface shadow-xl border border-border-default/50">
    <div v-if="title || $slots.header" class="shrink-0 px-6 py-4 border-b border-border-default flex items-center justify-between bg-canvas-surface z-10">
      <div v-if="title" class="flex flex-col">
        <h1 class="text-xl font-bold text-content-primary tracking-tight">{{ title }}</h1>
        <p v-if="subtitle" class="text-sm text-content-secondary mt-0.5">{{ subtitle }}</p>
      </div>
      <div v-else><slot name="header"></slot></div>
      <div class="flex items-center gap-3"><slot name="toolbar"></slot></div>
    </div>
    <div class="flex-1 relative" :class="disableScroll ? 'overflow-hidden' : 'overflow-y-auto custom-scrollbar'">
      <div class="h-full" :class="{ 'p-6': !noPadding }"><slot></slot></div>
    </div>
  </div>
</template>
