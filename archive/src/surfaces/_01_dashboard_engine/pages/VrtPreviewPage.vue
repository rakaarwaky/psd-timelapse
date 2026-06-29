<script setup lang="ts">
/**
 * VrtPreviewPage — Visual Regression Test Dedicated Component
 * ==========================================================
 * Only available when node_env / testing mode is enabled.
 * Waits for Playwright to inject backend payload data (window.__VRT_INJECTED_STATE__)
 * then renders the UI to be ready for photo/screenshot for snapshot comparison.
 */
import { ref, onMounted } from 'vue';
import { NSpin } from 'naive-ui';

const isReady = ref(false);
const scenarioState = ref<any>(null);

onMounted(() => {
  // Playwright will dispatch this event after loading JSON data to window memory
  window.addEventListener('vrt-data-ready', () => {
    const data = (window as any).__VRT_INJECTED_STATE__;
    if (data) {
      scenarioState.value = data;
      // Give a slight pause so DOM is truly finished rendering before allowing photo
      setTimeout(() => {
        isReady.value = true;
      }, 300); // 300ms natural easing debounce
    }
  });

  // If Playwright bypasses event
  if ((window as any).__VRT_INJECTED_STATE__) {
     scenarioState.value = (window as any).__VRT_INJECTED_STATE__;
     isReady.value = true;
  }
});
</script>

<template>
  <div class="vrt-container min-h-screen bg-black flex items-center justify-center">
    <!-- Loading Indicator for Playwright to wait -->
    <n-spin v-if="!isReady" size="large" />

    <!-- Render Area to be screenshot by Playwright (Visual Regression Target) -->
    <div
        v-else
        class="video-preview-vrt-container relative boundary border-[#333]"
        :style="{ width: scenarioState?.width + 'px' || '1080px', height: scenarioState?.height + 'px' || '1920px' }"
    >
        <!-- This is where we simulate Player/Canvas components drawing Backend Python Compositing results -->
        <!-- This is a simple mockup layer to prove the pipeline works -->

        <!-- Base Layer -->
        <div v-for="(layer, index) in scenarioState?.layers || []"
             :key="index"
             class="absolute"
             :style="{
                left: layer.x + 'px',
                top: layer.y + 'px',
                width: layer.w + 'px',
                height: layer.h + 'px',
                opacity: layer.opacity,
                backgroundColor: layer.color || 'blue'
             }">
             {{ layer.name }}
        </div>

        <!-- Special class indicator that Playwright script will 'await expect(loc).toBeAttached()' -->
        <div class="vrt-render-complete-indicator hidden"></div>
    </div>
  </div>
</template>

<style scoped>
.vrt-container {
    padding: 0;
    margin: 0;
}
.video-preview-vrt-container {
    /* Mencegah gambar terekspansi dari containernya saat mengambil snapshot piksel */
    overflow: hidden; 
    background-color: #0b0c10;
}
</style>
