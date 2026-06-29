<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useAppStore } from '../stores/appStore';
import { useRenderStore } from '../stores/renderStore';

const route = useRoute();
const router = useRouter();
const appStore = useAppStore();
const renderStore = useRenderStore();

const navigation = [
  { name: 'Home', path: '/', icon: 'home' },
  { name: 'Render', path: '/render', icon: 'animation' },
  { name: 'History', path: '/history', icon: 'history' },
  { name: 'Settings', path: '/settings', icon: 'settings' },
];

const currentPath = computed(() => route.path);
</script>

<template>
  <div class="flex h-screen overflow-hidden bg-[var(--color-background-dark)]">
    <!-- Sidebar -->
    <aside 
      class="border-r border-[var(--color-border-dark)] bg-[var(--color-panel-dark)] transition-all duration-300 flex flex-col"
      :class="appStore.sidebarCollapsed ? 'w-16' : 'w-64'"
    >
      <div class="flex items-center justify-between h-16 px-4 border-b border-[var(--color-border-dark)]">
        <div class="flex items-center gap-3 overflow-hidden" v-if="!appStore.sidebarCollapsed">
          <div class="w-8 h-8 rounded bg-[var(--color-primary)] flex items-center justify-center text-white font-bold text-sm">
            Cl
          </div>
          <span class="font-semibold text-white whitespace-nowrap">Timelapse</span>
        </div>
        <div class="w-8 h-8 rounded bg-[var(--color-primary)] flex items-center justify-center text-white font-bold text-sm mx-auto" v-else>
          Cl
        </div>
        
        <button 
          @click="appStore.toggleSidebar" 
          v-if="!appStore.sidebarCollapsed"
          class="ui-button text-[#888] p-1 rounded hover:bg-[#333]"
        >
          <span class="material-symbols-outlined text-[18px]">dock_to_left</span>
        </button>
      </div>

      <nav class="flex-1 py-4 overflow-y-auto overflow-x-hidden">
        <ul class="space-y-1 px-2">
          <li v-for="item in navigation" :key="item.path">
            <button 
              @click="router.push(item.path)"
              class="w-full flex items-center gap-3 px-3 py-2 rounded-md transition-colors text-left"
              :class="currentPath === item.path ? 'bg-[var(--color-primary)] text-white' : 'text-[#888] hover:bg-[#333] hover:text-white'"
              :title="appStore.sidebarCollapsed ? item.name : ''"
            >
              <span class="material-symbols-outlined">{{ item.icon }}</span>
              <span v-if="!appStore.sidebarCollapsed" class="text-sm font-medium whitespace-nowrap">{{ item.name }}</span>
            </button>
          </li>
        </ul>
      </nav>

      <div class="p-4 border-t border-[var(--color-border-dark)]">
        <button 
          @click="appStore.toggleSidebar" 
          v-if="appStore.sidebarCollapsed"
          class="w-full mt-2 flex justify-center text-[#888] hover:text-white"
        >
          <span class="material-symbols-outlined">menu</span>
        </button>
      </div>
    </aside>

    <!-- Main Content -->
    <main class="flex-1 flex flex-col min-w-0 overflow-hidden relative">
      <!-- Header -->
      <header class="h-16 border-b border-[var(--color-border-dark)] bg-[var(--color-panel-dark)] flex items-center justify-between px-6 z-10 shrink-0">
        <h2 class="text-lg font-medium text-white">{{ route.name }}</h2>
        
        <div class="flex items-center gap-4">
          <div 
            class="flex items-center gap-2 text-xs font-medium cursor-pointer"
            :class="renderStore.isServerAvailable ? 'text-green-500' : 'text-zinc-500'"
            @click="renderStore.checkServer"
            title="Click to check server status"
          >
            <span class="material-symbols-outlined text-[16px]">
              {{ renderStore.isServerAvailable ? 'cloud_done' : 'cloud_off' }}
            </span>
            <span>{{ renderStore.isServerAvailable ? 'Online' : 'Offline' }}</span>
          </div>
        </div>
      </header>

      <!-- Content Area -->
      <div class="flex-1 overflow-auto bg-[var(--color-canvas-dark)]">
        <div class="max-w-[1200px] w-full mx-auto p-8 selection:bg-[var(--color-primary)] selection:text-white pb-32">
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </div>
      </div>
    </main>
  </div>
</template>
