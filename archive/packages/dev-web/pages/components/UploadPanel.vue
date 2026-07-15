<!--
Tujuan: Menyediakan antarmuka unggah file PSD dengan progres pelacakan.
Masalah: Pengguna membutuhkan cara mudah untuk mengunggah aset PSD ke sistem untuk diproses.
Solusi: Mengimplementasikan area drag-and-drop dengan validasi tipe file dan ukuran, serta integrasi ke API proyek.
-->
<script setup lang="ts">
/**
 * UploadPanel — PSD File Upload Component
 * ========================================
 * Drag & drop upload area for .psd files with progress tracking.
 * Connects to POST /api/projects to create project + trigger render.
 */
import { ref, computed } from 'vue';
import { NUpload, NProgress, NAlert, NText, NSpace, NCard, useMessage } from 'naive-ui';
import type { UploadFileInfo } from 'naive-ui';

const emit = defineEmits<{
  (e: 'upload-complete', projectId: string): void;
  (e: 'file-selected', valid: boolean): void;
}>();

const message = useMessage();
const fileList = ref<UploadFileInfo[]>([]);
const uploading = ref(false);
const uploadProgress = ref(0);
const lastError = ref('');

const MAX_SIZE_BYTES = 1024 * 1024 * 1024; // 1GB

const isValidFile = computed(() => {
  if (fileList.value.length === 0) return false;
  const file = fileList.value[0];
  const name = file.name?.toLowerCase() || '';
  return name.endsWith('.psd') && (file.file?.size ?? 0) <= MAX_SIZE_BYTES;
});

const fileSizeText = computed(() => {
  if (fileList.value.length === 0) return '';
  const size = fileList.value[0].file?.size ?? 0;
  if (size > 1024 * 1024) return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  return `${(size / 1024).toFixed(1)} KB`;
});

function handleFileChange(options: UploadFileInfo[]) {
  fileList.value = options.slice(-1); // Only keep last file
  lastError.value = '';
  
  if (fileList.value.length > 0) {
    const file = fileList.value[0];
    if (!file.name?.toLowerCase().endsWith('.psd')) {
      lastError.value = 'Format file harus .psd';
      fileList.value = [];
      emit('file-selected', false);
    } else if ((file.file?.size ?? 0) > MAX_SIZE_BYTES) {
      lastError.value = 'Ukuran file maksimal 1 GB';
      fileList.value = [];
      emit('file-selected', false);
    } else {
      emit('file-selected', true);
    }
  } else {
    emit('file-selected', false);
  }
}

async function handleUpload(options?: { render_config?: string }) {
  if (!isValidFile.value || uploading.value) return;

  uploading.value = true;
  uploadProgress.value = 0;
  lastError.value = '';

  const file = fileList.value[0].file;
  if (!file) return;

  try {
    // We import our configured services here
    const { mediaService } = await import('@/shared/api/services');
    
    // Parse extra config if provided
    let config = undefined;
    if (options?.render_config) {
      try {
        config = JSON.parse(options.render_config);
      } catch (e) {
        console.error('Failed to parse render_config:', e);
      }
    }
    
    // Step 1: Simulated Upload Progress
    const progressInterval = setInterval(() => {
      if (uploadProgress.value < 85) {
        uploadProgress.value += 5;
      }
    }, 500);

    // Step 2: Upload Raw PSD File & Create Job
    const uploadRes = await mediaService.uploadFile(file, config);
    clearInterval(progressInterval);
    uploadProgress.value = 100;

    message.success('File berhasil diunggah & Render dijadwalkan!');
    emit('upload-complete', uploadRes.job_id);
    fileList.value = [];

  } catch (err: any) {
    lastError.value = err.message || 'Upload gagal';
    message.error(lastError.value);
  } finally {
    uploading.value = false;
  }
}

defineExpose({ handleUpload });
</script>

<template>
  <n-card title="📤 Upload PSD File" :bordered="false" class="upload-panel">
    <n-space vertical :size="16">
      <!-- Drop Zone -->
      <n-upload
        :file-list="fileList"
        :max="1"
        :default-upload="false"
        accept=".psd"
        :disabled="uploading"
        @update:file-list="handleFileChange"
        :show-file-list="false"
        directory-dnd
      >
        <div
          class="drop-zone"
          :class="{ 'has-file': fileList.length > 0, 'uploading': uploading }"
        >
          <div v-if="fileList.length === 0" class="drop-zone-empty">
            <span class="drop-icon">🎨</span>
            <n-text class="text-gray-400">
              Drag & drop file <strong>.psd</strong> di sini
            </n-text>
            <n-text depth="3" class="text-xs">atau klik untuk memilih (maks 1 GB)</n-text>
          </div>
          <div v-else class="drop-zone-loaded">
            <span class="file-icon">📄</span>
            <div>
              <n-text strong>{{ fileList[0].name }}</n-text>
              <br />
              <n-text depth="3">{{ fileSizeText }}</n-text>
            </div>
          </div>
        </div>
      </n-upload>

      <!-- Progress -->
      <n-progress
        v-if="uploading"
        type="line"
        :percentage="uploadProgress"
        :indicator-placement="'inside'"
        processing
      />

      <!-- Error -->
      <n-alert v-if="lastError" type="error" :show-icon="true" closable>
        {{ lastError }}
      </n-alert>
    </n-space>
  </n-card>
</template>

<style scoped>
.upload-panel {
  background: rgba(20, 22, 30, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
}

.drop-zone {
  border: 2px dashed rgba(100, 120, 255, 0.3);
  border-radius: 10px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s ease;
  background: rgba(30, 32, 45, 0.5);
}

.drop-zone:hover {
  border-color: rgba(100, 120, 255, 0.6);
  background: rgba(40, 42, 55, 0.7);
}

.drop-zone.has-file {
  border-color: rgba(0, 200, 120, 0.5);
  background: rgba(0, 200, 120, 0.05);
}

.drop-zone.uploading {
  opacity: 0.7;
  pointer-events: none;
}

.drop-zone-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.drop-icon {
  font-size: 48px;
  margin-bottom: 8px;
}

.drop-zone-loaded {
  display: flex;
  align-items: center;
  gap: 16px;
  justify-content: center;
}

.file-icon {
  font-size: 36px;
}
</style>
