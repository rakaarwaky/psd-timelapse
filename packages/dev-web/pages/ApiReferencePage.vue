<script setup lang="ts">
/**
 * ApiReferencePage — API Explorer Wrapper
 * =========================================
 * Tujuan: Proxy ke existing ApiExplorerPanel component.
 * Masalah: Inline di MissionControl.vue (L417-L419).
 * Solusi: Thin wrapper page.
 */
import ApiExplorerPanel from './components/ApiExplorerPanel.vue';
</script>

<template>
  <div class="h-full overflow-hidden">
    <ApiExplorerPanel />
  </div>
</template>
