<script setup lang="ts">
/**
 * MediaPage — File Browser & Upload
 * ====================================
 * Tujuan: Browse dan upload PSD files.
 * Masalah: Inline di MissionControl.vue (L153-L182), dropzone tidak fungsional.
 * Solusi: Integrated UploadPanel component + typed mediaService.
 */
import { ref, onMounted } from 'vue';
import { NIcon, NButton, useMessage } from 'naive-ui';
import { CloudUploadOutline, FolderOpenOutline, DocumentTextOutline } from '@vicons/ionicons5';
import { mediaService, type MediaFile } from '@/shared/api/services';
import UploadPanel from './components/UploadPanel.vue';

const message = useMessage();
const mediaFiles = ref<MediaFile[]>([]);
const loading = ref(true);
const showUpload = ref(false);

async function fetchFiles() {
  loading.value = true;
  try {
    mediaFiles.value = await mediaService.listFiles();
  } catch {
    message.warning('Gagal memuat daftar media');
  } finally {
    loading.value = false;
  }
}

function onUploadComplete() {
  showUpload.value = false;
  message.success('Upload berhasil!');
  fetchFiles();
}

function formatSize(size?: number) {
  if (!size) return '—';
  if (size > 1024 * 1024) return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  if (size > 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${size} B`;
}

onMounted(fetchFiles);
</script>

<template>
  <div class="p-6 space-y-4">
    <div class="flex items-center justify-between">
      <div class="text-sm text-slate-400">Browse and upload PSD files</div>
      <n-button type="primary" size="small" @click="showUpload = !showUpload">
        <template #icon><n-icon><CloudUploadOutline /></n-icon></template>Upload PSD
      </n-button>
    </div>

    <!-- Upload Panel (togglable) -->
    <UploadPanel v-if="showUpload" @upload-complete="onUploadComplete" />

    <!-- File List -->
    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl overflow-hidden">
      <div class="px-4 py-2.5 border-b border-cosmos-panel flex items-center gap-2">
        <n-icon size="14" class="text-amber-400"><FolderOpenOutline /></n-icon>
        <span class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">File Browser</span>
        <span class="ml-auto text-[9px] font-mono text-slate-600">{{ mediaFiles.length }} items</span>
      </div>
      <div v-if="loading" class="p-12 text-center text-slate-600 italic text-sm animate-pulse">Loading files...</div>
      <div v-else-if="mediaFiles.length === 0" class="p-12 text-center text-slate-600 italic text-sm">
        No media files found. Upload a PSD to begin.
      </div>
      <div v-else class="divide-y divide-cosmos-panel/50">
        <div v-for="f in mediaFiles" :key="f.path" class="px-4 py-2.5 flex items-center gap-3 hover:bg-cosmos-panel/30 transition-colors">
          <n-icon size="16" :class="f.type === 'directory' ? 'text-amber-400' : 'text-indigo-400'">
            <component :is="f.type === 'directory' ? FolderOpenOutline : DocumentTextOutline" />
          </n-icon>
          <span class="text-sm text-slate-200 flex-1">{{ f.name }}</span>
          <span class="text-[10px] font-mono text-slate-500">{{ formatSize(f.size) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
