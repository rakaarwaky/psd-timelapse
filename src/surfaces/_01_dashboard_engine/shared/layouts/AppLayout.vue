<!--
Tujuan: Layout utama aplikasi yang mendefinisikan struktur grid global termasuk sidebar dan viewport konten.
Masalah: Aplikasi membutuhkan kerangka kerja navigasi permanen yang membungkus seluruh halaman yang dikelola oleh vue-router.
Solusi: Komponen root layout dengan grid layout, integrasi SideBar tetap, Toaster untuk notifikasi, dan router-view untuk rendering halaman.
-->
<script setup lang="ts">
import { Toaster } from 'vue-sonner';
import SideBar from '@/pages/sidebar/components/SideBar.vue';
</script>

<template>
  <Toaster richColors position="bottom-right" />
  <div class="h-screen w-screen grid grid-cols-[250px_1fr] bg-canvas-base text-content-primary overflow-hidden">
    
    <!-- 
      SIDEBAR (Layer 2)
      - Fixed width (defined in grid)
      - Static position
    -->
    <SideBar class="h-full border-r border-border-default bg-canvas-surface" />

    <!-- 
      MAIN COLUMN (Layer 3)
      - Flex column to stack Header and Viewport
    -->
    <div class="flex flex-col h-full min-h-0 min-w-0 bg-canvas-base relative overflow-hidden">
      
      <!-- HEADER -->
      <!-- We wrap it to ensure it doesn't shrink -->
      <div class="shrink-0 z-20 bg-canvas-base/95 backdrop-blur-sm border-b border-border-default/50">
        <!-- <DashboardHeader 
          @refresh="handleRefresh" 
          @open-docs="handleDocs"
          @open-settings="handleSettings"
          class="mb-0 border-b-0 px-8 py-4" 
        /> -->
      </div>
      <!-- 
        VIEWPORT (The Canvas)
        - This is the ONLY thing that scrolls
        - Neural Fade transition for content
      -->
      <main class="flex-1 overflow-hidden relative bg-canvas-base">
        <!-- 
          Containerization wrapper 
          Ensures standard padding for all pages 
        -->
        <div class="h-full relative w-full">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>
