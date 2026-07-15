<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { toast } from 'vue-sonner';

const emit = defineEmits<{
  (e: 'file-selected', file: File): void
}>();

const isTauri = ref(false);
const fileInputRef = ref<HTMLInputElement | null>(null);
const isDragging = ref(false);

onMounted(() => {
  try {
    // @ts-ignore
    if (window.__TAURI_INTERNALS__) isTauri.value = true;
  } catch {
    isTauri.value = false;
  }
});

const handleSelectFile = async () => {
  if (isTauri.value) {
    try {
      const { open } = await import('@tauri-apps/plugin-dialog');
      const selected = await open({
        multiple: false,
        filters: [{ name: 'PSD Files', extensions: ['psd', 'psb'] }]
      });
      
      if (selected && typeof selected === 'string') {
        const fileName = selected.split('/').pop() || selected;
        // Tauri file dialog bypasses the File object creation, for simplicity we 
        // return a fake file object here just to carry the name
        emit('file-selected', new File([""], fileName, { type: "image/vnd.adobe.photoshop" }));
      }
    } catch (err) {
      console.error('Failed to open dialog:', err);
    }
  } else {
    fileInputRef.value?.click();
  }
};

const handleFileInputChange = (event: Event) => {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (file) emit('file-selected', file);
  input.value = '';
};

const handleDragOver = (e: DragEvent) => { e.preventDefault(); isDragging.value = true; };
const handleDragLeave = () => { isDragging.value = false; };
const handleDrop = (e: DragEvent) => {
  e.preventDefault();
  isDragging.value = false;
  const file = e.dataTransfer?.files[0];
  if (file && (file.name.endsWith('.psd') || file.name.endsWith('.psb'))) {
    emit('file-selected', file);
  } else {
    toast.error('Please drop a valid .psd or .psb file');
  }
};
</script>

<template>
  <div 
    class="card border-2 border-dashed py-24 px-8 text-center cursor-pointer transition-all duration-300 flex flex-col items-center justify-center group outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
    :class="isDragging ? 'border-green-500 bg-green-500/5' : 'border-[#444] hover:border-[var(--color-primary)] hover:bg-[#258aef]/5'"
    @click="handleSelectFile"
    @dragover="handleDragOver"
    @dragleave="handleDragLeave"
    @drop="handleDrop"
    tabindex="0"
    @keydown.enter="handleSelectFile"
  >
    <input
      ref="fileInputRef"
      type="file"
      accept=".psd,.psb"
      class="hidden"
      @change="handleFileInputChange"
    />
    <div 
      class="w-20 h-20 rounded-full flex items-center justify-center mb-6 transition-colors duration-300"
      :class="isDragging ? 'bg-green-500/20 text-green-500' : 'bg-[#333] text-[#888] group-hover:bg-[#258aef]/20 group-hover:text-[var(--color-primary)]'"
    >
      <span class="material-symbols-outlined text-[40px]">file_upload</span>
    </div>
    <h3 class="text-xl font-medium text-white mb-2">Click or drag PSD file here</h3>
    <p class="text-[#888] mb-6">Supports .psd and .psb files up to 2GB</p>
    <button class="bg-[#333] text-white px-5 py-2.5 rounded font-medium group-hover:bg-[#444] transition-colors pointer-events-none">
      Select File
    </button>
  </div>
</template>
