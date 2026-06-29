<script setup lang="ts">
/**
 * PageSkeleton — Reusable Loading Skeleton
 * ==========================================
 * Tujuan: Shimmer loading states untuk page content.
 * Digunakan di semua page saat data masih loading.
 */
defineProps<{
  rows?: number;
  showHeader?: boolean;
  showStats?: boolean;
}>();
</script>

<template>
  <div class="p-6 space-y-4 animate-pulse">
    <!-- Header skeleton -->
    <div v-if="showHeader !== false" class="flex items-center justify-between">
      <div class="skeleton-pulse h-4 w-48"></div>
      <div class="skeleton-pulse h-8 w-28 rounded-lg"></div>
    </div>

    <!-- Stats row skeleton -->
    <div v-if="showStats" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div v-for="i in 4" :key="i" class="bg-[#12141c] border border-[#1e2030] rounded-xl p-4">
        <div class="skeleton-pulse h-3 w-16 mb-2"></div>
        <div class="skeleton-pulse h-7 w-12 mb-1"></div>
        <div class="skeleton-pulse h-2 w-10"></div>
      </div>
    </div>

    <!-- Table/content skeleton -->
    <div class="bg-[#12141c] border border-[#1e2030] rounded-xl overflow-hidden">
      <!-- Table header -->
      <div class="px-4 py-3 border-b border-[#1e2030] flex gap-8">
        <div class="skeleton-pulse h-3 w-20"></div>
        <div class="skeleton-pulse h-3 w-16"></div>
        <div class="skeleton-pulse h-3 w-24"></div>
        <div class="skeleton-pulse h-3 w-20"></div>
      </div>
      <!-- Table rows -->
      <div v-for="i in (rows || 5)" :key="i" class="px-4 py-3.5 border-b border-[#1e2030]/50 flex items-center gap-8">
        <div class="flex items-center gap-2.5 w-32">
          <div class="skeleton-pulse h-8 w-8 rounded-full shrink-0"></div>
          <div class="skeleton-pulse h-3 w-20"></div>
        </div>
        <div class="skeleton-pulse h-5 w-14 rounded-full"></div>
        <div class="skeleton-pulse h-3 w-32"></div>
        <div class="skeleton-pulse h-3 w-20 ml-auto"></div>
      </div>
    </div>
  </div>
</template>
