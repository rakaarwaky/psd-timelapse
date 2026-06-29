<!--
Tujuan: Mengatur parameter konfigurasi sebelum memulai proses render.
Masalah: Setiap PSD mungkin membutuhkan pengaturan output (resolusi, FPS, codec) yang berbeda.
Solusi: Form reaktif yang memungkinkan penyesuaian parameter render dengan pratinjau ringkasan konfigurasi.
-->
<script setup lang="ts">
/**
 * RenderConfigForm — Render Configuration Form
 * ==============================================
 * Form for setting render parameters before submitting a job.
 * Serializes to render_config JSON matching RenderConfigEntity.
 */
import { reactive } from 'vue';
import {
  NCard, NForm, NFormItem, NSelect, NInputNumber, NButton,
  NSwitch, NText, NDivider, NGrid, NGi, NTooltip
} from 'naive-ui';
import type { SelectOption } from 'naive-ui';

const emit = defineEmits<{
  (e: 'submit', config: Record<string, any>): void;
}>();

const form = reactive({
  fps: 30,
  width: 1080,
  height: 1920,
  quality: 85,
  overlay_mode: 'clean',
  aspect_ratio: '9:16',
  cursor_strategy: 'hybrid',
  easing_type: 'cubic-bezier',
  use_gpu: false,
  codec: 'h264',
  format: 'mp4',
});

const aspectRatioOptions: SelectOption[] = [
  { label: '📱 Portrait 9:16 (TikTok/Reels)', value: '9:16' },
];

const overlayModeOptions: SelectOption[] = [
  { label: '✨ Clean — Overlay profesional bersih', value: 'clean' },
  { label: '🌑 Dark — Overlay tema gelap', value: 'dark' },
  { label: '🚫 None — Tanpa overlay', value: 'none' },
];

const codecOptions: SelectOption[] = [
  { label: 'H.264 (Default, kompatibel luas)', value: 'h264' },
  { label: 'H.265/HEVC (Kualitas tinggi, ukuran kecil)', value: 'h265' },
  { label: 'ProRes (Lossless, ukuran besar)', value: 'prores' },
];

const cursorStrategyOptions: SelectOption[] = [
  { label: '🖱️ Drag & Drop — Layer ditarik masuk via Bézier path', value: 'drag' },
  { label: '🖌️ Brush Reveal — Layer fade-in dengan brushing motion', value: 'brush' },
  { label: '🔄 Hybrid — Otomatis pilih berdasarkan tipe layer', value: 'hybrid' },
];

const easingOptions: SelectOption[] = [
  { label: '🎯 Cubic Bézier (Natural, rekomendasi)', value: 'cubic-bezier' },
  { label: '📈 Ease In-Out (Smooth)', value: 'ease-in-out' },
  { label: '📏 Linear (Konstan)', value: 'linear' },
  { label: '🎢 Spring (Bouncy)', value: 'spring' },
];

// Auto-update resolution when aspect ratio changes
function onAspectRatioChange(value: string) {
  form.aspect_ratio = value;
  form.width = 1080;
  form.height = 1920;
}

function handleSubmit() {
  emit('submit', { ...form });
}
</script>

<template>
  <n-card title="⚙️ Konfigurasi Render" :bordered="false" class="config-panel">
    <n-form label-placement="top" size="small">
      
      <n-grid :cols="2" :x-gap="16" :y-gap="4">
        <!-- Aspect Ratio -->
        <n-gi>
          <n-form-item label="Rasio Aspek">
            <n-select
              :value="form.aspect_ratio"
              :options="aspectRatioOptions"
              @update:value="onAspectRatioChange"
            />
          </n-form-item>
        </n-gi>

        <!-- Overlay Mode -->
        <n-gi>
          <n-form-item label="Overlay Mode">
            <n-select
              v-model:value="form.overlay_mode"
              :options="overlayModeOptions"
            />
          </n-form-item>
        </n-gi>
      </n-grid>

      <n-divider style="margin: 8px 0;" />

      <n-grid :cols="2" :x-gap="16" :y-gap="4">
        <!-- Cursor Strategy -->
        <n-gi>
          <n-form-item>
            <template #label>
              <n-tooltip trigger="hover">
                <template #trigger>
                  <span class="flex items-center gap-1 cursor-help border-b border-dashed border-slate-500 w-max">
                    Gaya Kursor
                  </span>
                </template>
                Menentukan animasi kursor saat menggambar setiap layer.<br/>
                <b>Drag</b>: Menarik layer masuk.<br/>
                <b>Brush</b>: Memunculkan dengan kuas.
              </n-tooltip>
            </template>
            <n-select
              v-model:value="form.cursor_strategy"
              :options="cursorStrategyOptions"
            />
          </n-form-item>
        </n-gi>

        <!-- Easing Type -->
        <n-gi>
          <n-form-item>
            <template #label>
              <n-tooltip trigger="hover">
                <template #trigger>
                   <span class="flex items-center gap-1 cursor-help border-b border-dashed border-slate-500 w-max">
                    Easing Animasi
                  </span>
                </template>
                Kecepatan akselerasi gerakan kursor.<br/>
                <b>Cubic Bézier</b> menghasilkan gerakan paling natural layaknya manusia.
              </n-tooltip>
            </template>
            <n-select
              v-model:value="form.easing_type"
              :options="easingOptions"
            />
          </n-form-item>
        </n-gi>
      </n-grid>

      <n-divider style="margin: 8px 0;" />

      <n-grid :cols="3" :x-gap="12" :y-gap="4">
        <!-- FPS -->
        <n-gi>
          <n-form-item label="Target FPS">
            <n-input-number
              v-model:value="form.fps"
              :min="15"
              :max="60"
              :step="5"
              style="width: 100%;"
            />
          </n-form-item>
        </n-gi>

        <!-- Quality -->
        <n-gi>
          <n-form-item label="Kualitas Video">
            <n-input-number
              v-model:value="form.quality"
              :min="30"
              :max="100"
              :step="5"
              style="width: 100%;"
            />
          </n-form-item>
        </n-gi>

        <!-- Codec -->
        <n-gi>
          <n-form-item label="Format Codec">
            <n-select v-model:value="form.codec" :options="codecOptions" />
          </n-form-item>
        </n-gi>
      </n-grid>

      <!-- GPU -->
      <n-form-item label="Akselerasi">
        <div class="flex items-center bg-black/30 px-3 py-2 rounded-lg w-full border border-white/5">
          <n-switch v-model:value="form.use_gpu" />
          <n-text depth="3" class="ml-3 text-sm">
            {{ form.use_gpu ? '🚀 GPU Rendering (Lebih cepat)' : 'CPU Mode (Mode standar)' }}
          </n-text>
        </div>
      </n-form-item>

      <n-divider style="margin: 12px 0;" />

      <!-- Summary -->
      <n-text depth="3" class="text-xs block mb-3 bg-indigo-900/20 p-2 rounded text-indigo-200 border border-indigo-500/20">
        ℹ️ Resolusi: <b>{{form.width}}×{{form.height}}</b> | Kecepatan: <b>{{ form.fps }}fps</b> | Codec: <b>{{ form.codec.toUpperCase() }} (Q{{form.quality}})</b>
      </n-text>

      <!-- Submit Button -->
      <n-button type="primary" block @click="handleSubmit" size="large" class="mt-2">
        Mulai Proses Render ✨
      </n-button>
    </n-form>
  </n-card>
</template>

<style scoped>
.config-panel {
  background: rgba(20, 22, 30, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
}
</style>
