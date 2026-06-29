<script setup lang="ts">
import { useRenderStore } from '../stores/renderStore';

const renderStore = useRenderStore();
</script>

<template>
  <div class="card p-0 overflow-hidden">
    <div class="px-6 py-4 border-b border-[var(--color-border-dark)] bg-white/[0.02]">
      <h3 class="text-lg font-medium text-white">Render Options</h3>
    </div>
    
    <div class="p-6 grid grid-cols-1 md:grid-cols-2 gap-6">
      <div class="space-y-2">
        <label class="block text-sm font-medium text-[#aaa]">Resolution</label>
        <select v-model="renderStore.settings.width" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
          <option :value="1080">1080x1920 (Vertical HD)</option>
          <option :value="2160">2160x3840 (Vertical 4K)</option>
          <option :value="1920">1920x1080 (Landscape HD)</option>
          <option :value="3840">3840x2160 (Landscape 4K)</option>
        </select>
      </div>

      <div class="space-y-2">
        <label class="block text-sm font-medium text-[#aaa]">Frame Rate</label>
        <select v-model="renderStore.settings.fps" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
          <option :value="24">24 FPS</option>
          <option :value="30">30 FPS</option>
          <option :value="60">60 FPS</option>
        </select>
      </div>

      <div class="space-y-2">
        <label class="block text-sm font-medium text-[#aaa]">Strategy</label>
        <select v-model="renderStore.settings.strategy" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
          <option value="staggered">Staggered</option>
          <option value="sequential">Sequential</option>
          <option value="parallel">Parallel</option>
        </select>
      </div>

      <div class="space-y-2">
        <label class="block text-sm font-medium text-[#aaa]">Easing</label>
        <select v-model="renderStore.settings.easingType" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
          <option value="cubic-bezier">Cubic Bézier</option>
          <option value="linear">Linear</option>
          <option value="ease-out">Ease Out</option>
        </select>
      </div>
    </div>
  </div>
</template>
