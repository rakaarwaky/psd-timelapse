<script setup lang="ts">
/**
 * Dashboard App
 * =============
 * Tujuan: Root Component with Naive UI Theme Provider + Vue Router.
 * Masalah: Previously hard-coded ke MissionControl.vue tanpa routing.
 * Solusi: router-view sebagai content renderer, tema dark konsisten.
 */
import { NConfigProvider, darkTheme, NMessageProvider, NDialogProvider } from 'naive-ui';
import { themeOverrides } from '@/shared/theme/naiveTheme';
</script>

<template>
  <n-config-provider :theme="darkTheme" :theme-overrides="themeOverrides">
    <n-message-provider>
      <n-dialog-provider>
        <div class="h-screen w-screen flex flex-col bg-[#0b0c10] text-gray-100 overflow-hidden">
          <router-view />
        </div>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>
