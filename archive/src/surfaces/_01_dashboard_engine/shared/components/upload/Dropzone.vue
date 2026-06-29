<!--
Tujuan: Menyediakan area interaktif untuk mengunggah file dengan dukungan drag-and-drop.
Masalah: Pengalaman pengguna saat mengunggah file PSD harus intuitif dan memberikan feedback visual selama interaksi.
Solusi: Komponen fungsional dengan validasi tipe/ukuran file, animasi state (dragging/loading), dan integrasi file input tersembunyi.
-->
<script setup lang="ts">
import { ref, computed } from "vue";

const props = defineProps<{
  accept?: string;
  maxSizeMB?: number;
  loading?: boolean;
}>();

const emit = defineEmits<{
  (e: "file-selected", file: File): void;
  (e: "error", message: string): void;
}>();

const isDragging = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);

const maxSizeBytes = computed(() => (props.maxSizeMB || 1024) * 1024 * 1024); // default 1GB

const handleDragOver = (e: DragEvent) => {
  e.preventDefault();
  isDragging.value = true;
};

const handleDragLeave = (e: DragEvent) => {
  e.preventDefault();
  isDragging.value = false;
};

const validateAndEmit = (file: File) => {
  if (file.size > maxSizeBytes.value) {
    emit("error", `File size exceeds the ${props.maxSizeMB || 1024}MB limit.`);
    return;
  }

  if (props.accept && !file.name.toLowerCase().endsWith(".psd")) {
    emit("error", "Only PSD files are supported.");
    return;
  }

  emit("file-selected", file);
};

const handleDrop = (e: DragEvent) => {
  e.preventDefault();
  isDragging.value = false;

  const files = e.dataTransfer?.files;
  if (files && files.length > 0) {
    validateAndEmit(files[0]);
  }
};

const handleFileSelect = (e: Event) => {
  const target = e.target as HTMLInputElement;
  const files = target.files;
  if (files && files.length > 0) {
    validateAndEmit(files[0]);
  }
  // Reset input so the same file can be selected again if needed
  if (fileInput.value) {
    fileInput.value.value = "";
  }
};

const triggerFileInput = () => {
  if (!props.loading && fileInput.value) {
    fileInput.value.click();
  }
};
</script>

<template>
  <div
    class="relative w-full rounded-xl border-2 border-dashed transition-all duration-300 ease-in-out cursor-pointer flex flex-col items-center justify-center p-12 overflow-hidden"
    :class="[
      isDragging
        ? 'border-indigo-500 bg-indigo-50/50 dark:bg-indigo-900/20'
        : 'border-gray-300 dark:border-gray-700 hover:border-gray-400 dark:hover:border-gray-500',
      loading ? 'opacity-50 cursor-not-allowed pointer-events-none' : '',
    ]"
    @dragover="handleDragOver"
    @dragleave="handleDragLeave"
    @drop="handleDrop"
    @click="triggerFileInput"
  >
    <input
      ref="fileInput"
      type="file"
      class="hidden"
      :accept="accept"
      @change="handleFileSelect"
      :disabled="loading"
    />

    <!-- Animation backdrop when dragging -->
    <div
      class="absolute inset-0 bg-linear-to-br from-indigo-500/10 to-purple-500/10 dark:from-indigo-500/20 dark:to-purple-500/20 transition-opacity duration-300"
      :class="isDragging ? 'opacity-100' : 'opacity-0'"
    ></div>

    <div class="relative z-10 flex flex-col items-center">
      <div
        class="w-16 h-16 mb-4 rounded-full bg-indigo-100 dark:bg-indigo-900/50 text-indigo-600 dark:text-indigo-400 flex items-center justify-center transition-transform duration-300"
        :class="isDragging ? 'scale-110 shadow-lg shadow-indigo-500/20' : ''"
      >
        <svg
          v-if="!loading"
          xmlns="http://www.w3.org/2000/svg"
          class="h-8 w-8"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
          />
        </svg>
        <svg
          v-else
          class="animate-spin h-8 w-8"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle
            class="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            stroke-width="4"
          ></circle>
          <path
            class="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
          ></path>
        </svg>
      </div>

      <h3 class="text-xl font-semibold text-gray-900 dark:text-white mb-2">
        <span v-if="loading">Uploading...</span>
        <span v-else-if="isDragging">Drop PSD file here</span>
        <span v-else>Click or drag PSD file to upload</span>
      </h3>

      <p class="text-sm text-gray-500 dark:text-gray-400 text-center max-w-sm">
        Supports .psd files up to {{ maxSizeMB || 1024 }}MB. Make sure all
        layers are fully visible before uploading.
      </p>
    </div>
  </div>
</template>
