<script setup lang="ts">
/**
 * RenderingPage — Full Render Pipeline UI
 * =========================================
 * Tujuan: End-to-end render flow: Upload → Config → Monitor → Download.
 * Masalah: MissionControl (L185-L227) hanya tampilkan data statis. 4 komponen orphan tidak terintegrasi.
 * Solusi: Step-based flow yang wire UploadPanel → RenderConfigForm → JobMonitor → ResultPanel.
 */
import { ref } from 'vue';
import { NButton, NSteps, NStep, useMessage } from 'naive-ui';
import UploadPanel from './components/UploadPanel.vue';
import RenderConfigForm from './components/RenderConfigForm.vue';
import JobMonitor from './components/JobMonitor.vue';
import ResultPanel from './components/ResultPanel.vue';
import CanvasRenderer from './components/CanvasRenderer.vue';

const message = useMessage();
const currentStep = ref(1);
const uploadedProjectId = ref<string | null>(null);
const renderConfig = ref<Record<string, any>>({});
const layers = ref<any[]>([]);
const canvasSize = ref({ width: 1080, height: 1920 });
const isInspecting = ref(false);

const uploadRef = ref<InstanceType<typeof UploadPanel> | null>(null);
const resultRef = ref<InstanceType<typeof ResultPanel> | null>(null);



const isFileSelected = ref(false);

function onFileSelected(valid: boolean) {
  isFileSelected.value = valid;
}

function nextToConfig() {
  if (isFileSelected.value) {
    currentStep.value = 2;
  }
}

function onConfigSubmit(config: Record<string, any>) {
  renderConfig.value = { ...config, layers: layers.value };
  
  // Go to step 3 first to show monitor
  currentStep.value = 3;
  message.info('Mengunggah & Memulai Render...');
  
  // Trigger the upload with render config
  if (uploadRef.value) {
    uploadRef.value.handleUpload({ render_config: JSON.stringify(renderConfig.value) });
  }
}

async function onUploadComplete(projectId: string) {
  uploadedProjectId.value = projectId;
  message.success('File PSD berhasil diunggah!');
  
  // Fetch layer info for inspection
  isInspecting.value = true;
  try {
    const response = await fetch(`http://localhost:8000/api/jobs/${projectId}/inspect`);
    if (!response.ok) throw new Error('Network response was not ok');
    const data = await response.json();
    layers.value = data.layers;
    canvasSize.value = { width: data.width, height: data.height };
    message.success('Struktur PSD berhasil dianalisis.');
  } catch (error) {
    console.error('Failed to inspect PSD:', error);
    message.error('Gagal menganalisis struktur PSD.');
  } finally {
    isInspecting.value = false;
  }
}

function onJobFinished(_jobId: string) {
  currentStep.value = 4;
  message.success('Render selesai! Video siap diunduh.');
  if (resultRef.value) {
    resultRef.value.fetchResults();
  }
}

function resetFlow() {
  currentStep.value = 1;
  uploadedProjectId.value = null;
  renderConfig.value = {};
  isFileSelected.value = false;
  if (uploadRef.value) {
    // optional reset of the upload panel
  }
}
</script>

<template>
  <div class="p-6 space-y-6">
    <!-- Header -->
    <div class="flex items-center justify-between">
      <div class="text-sm text-slate-400">Upload PSD → Configure → Render → Download</div>
      <n-button v-if="currentStep > 1" size="small" quaternary @click="resetFlow">🔄 Reset Flow</n-button>
    </div>

    <!-- Step Indicator -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
      <n-steps :current="currentStep" size="small">
        <n-step title="Upload PSD" description="Pilih file .psd" />
        <n-step title="Konfigurasi" description="Atur parameter render" />
        <n-step title="Rendering" description="Proses berjalan" />
        <n-step title="Download" description="Video siap" />
      </n-steps>
    </div>

    <!-- Step Content -->
    <div class="space-y-4">
      <!-- Step 1: Upload (v-show so component ref is maintained) -->
      <div v-show="currentStep === 1">
        <UploadPanel ref="uploadRef" @file-selected="onFileSelected" @upload-complete="onUploadComplete" />
        <div class="mt-4 flex justify-end" v-if="currentStep === 1">
          <n-button type="primary" :disabled="!isFileSelected" @click="nextToConfig">Lanjut ke Konfigurasi ➡️</n-button>
        </div>
      </div>

      <!-- Step 2: Config -->
      <div v-if="currentStep === 2">
        <n-button class="mb-4" size="small" @click="currentStep = 1">⬅️ Kembali</n-button>
        
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <!-- Form Left (1/3) -->
          <div class="lg:col-span-1">
            <RenderConfigForm @submit="onConfigSubmit" />
          </div>
          
          <!-- Canvas Right (2/3) -->
          <div class="lg:col-span-2">
            <CanvasRenderer 
              v-model:layers="layers" 
              :width="canvasSize.width" 
              :height="canvasSize.height" 
            />
            
            <div class="mt-4 bg-cosmos-bg border border-cosmos-panel rounded-xl p-4">
               <h3 class="text-xs uppercase tracking-widest text-slate-500 mb-3">Daftar Layer Terdeteksi</h3>
               <div class="space-y-2 max-h-50 overflow-y-auto pr-2">
                  <div v-for="layer in layers" :key="layer.id" 
                       class="flex items-center justify-between p-2 rounded bg-black/20 border border-white/5 text-xs">
                    <span :class="{'text-slate-500': !layer.visible}">{{ layer.name }}</span>
                    <span class="text-[10px] text-slate-600 font-mono">{{ Math.round(layer.x) }}, {{ Math.round(layer.y) }}</span>
                  </div>
               </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Step 3: Monitor -->
      <div v-show="currentStep === 3">
        <JobMonitor @job-finished="onJobFinished" />
      </div>

      <!-- Step 4: Results -->
      <div v-if="currentStep === 4">
        <ResultPanel ref="resultRef" />
        <div class="mt-4 flex justify-center">
            <n-button type="primary" @click="resetFlow">✨ Render PSD Lain</n-button>
        </div>
      </div>
    </div>
  </div>
</template>
