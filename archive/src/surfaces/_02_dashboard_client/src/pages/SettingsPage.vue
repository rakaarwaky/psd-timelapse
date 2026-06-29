<script setup lang="ts">
import { useRenderStore } from '../stores/renderStore';

const renderStore = useRenderStore();
</script>

<template>
  <div class="max-w-3xl mx-auto animate-in fade-in slide-in-from-bottom-4 duration-500">
    <div class="mb-8">
      <h1 class="text-3xl font-bold tracking-tight text-white mb-2">Settings</h1>
      <p class="text-[var(--color-text-normal)]">Configure default behaviors and application preferences.</p>
    </div>

    <div class="space-y-8">
      <!-- Connection Settings -->
      <section class="card p-0 overflow-hidden">
        <div class="p-4 border-b border-[var(--color-border-dark)] bg-white/[0.02]">
          <h2 class="text-lg font-medium text-white">Connection</h2>
          <p class="text-xs text-[#888] mt-1">Configure backend API connection details.</p>
        </div>
        
        <div class="p-6 space-y-4">
          <div>
            <label class="block text-sm font-medium mb-1.5 text-[#aaa]">API Server URL</label>
            <div class="flex gap-3">
              <input 
                type="text" 
                value="http://localhost:8000/api"
                class="flex-1 bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none transition-colors"
                readonly
              />
              <button 
                @click="renderStore.checkServer"
                class="bg-[#333] hover:bg-[#444] text-white px-4 py-2 rounded-md font-medium transition-colors text-sm flex items-center gap-2 whitespace-nowrap"
              >
                <span class="material-symbols-outlined text-[16px]">sync</span>
                Check Connection
              </button>
            </div>
          </div>
          
          <div class="p-3 rounded border" :class="renderStore.isServerAvailable ? 'border-green-500/20 bg-green-500/5' : 'border-red-500/20 bg-red-500/5'">
            <div class="flex items-center gap-2" :class="renderStore.isServerAvailable ? 'text-green-400' : 'text-red-400'">
              <span class="material-symbols-outlined">{{ renderStore.isServerAvailable ? 'cloud_done' : 'cloud_off' }}</span>
              <span class="font-medium text-sm">{{ renderStore.isServerAvailable ? 'Connected to PsdTimelapse Engine' : 'Cannot connect to server. Is it running?' }}</span>
            </div>
          </div>
        </div>
      </section>

      <!-- Default Render Settings -->
      <section class="card p-0 overflow-hidden">
        <div class="p-4 border-b border-[var(--color-border-dark)] bg-white/[0.02]">
          <h2 class="text-lg font-medium text-white">Default Render Settings</h2>
          <p class="text-xs text-[#888] mt-1">These settings will be pre-selected for new renders.</p>
        </div>
        
        <div class="p-6 grid grid-cols-1 sm:grid-cols-2 gap-6">
          <div>
            <label class="block text-sm font-medium mb-1.5 text-[#aaa]">Resolution</label>
            <select v-model="renderStore.settings.width" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
              <option :value="1080">1080x1920 (Vertical HD)</option>
              <option :value="2160">2160x3840 (Vertical 4K)</option>
              <option :value="1920">1920x1080 (Landscape HD)</option>
            </select>
          </div>
          
          <div>
            <label class="block text-sm font-medium mb-1.5 text-[#aaa]">Frame Rate</label>
            <select v-model="renderStore.settings.fps" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
              <option :value="24">24 FPS (Cinematic)</option>
              <option :value="30">30 FPS (Standard)</option>
              <option :value="60">60 FPS (Smooth)</option>
            </select>
          </div>

          <div>
            <label class="block text-sm font-medium mb-1.5 text-[#aaa]">Animation Strategy</label>
            <select v-model="renderStore.settings.strategy" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
              <option value="staggered">Staggered (Overlapping)</option>
              <option value="sequential">Sequential (One by one)</option>
              <option value="parallel">Parallel (All at once)</option>
            </select>
          </div>

          <div>
            <label class="block text-sm font-medium mb-1.5 text-[#aaa]">Default Easing</label>
            <select v-model="renderStore.settings.easingType" class="w-full bg-[#111] border border-[#444] rounded-md px-3 py-2 text-sm text-white focus:border-[var(--color-primary)] focus:outline-none">
              <option value="cubic-bezier">Cubic Bézier (Natural)</option>
              <option value="ease-out">Ease Out</option>
              <option value="linear">Linear</option>
            </select>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
