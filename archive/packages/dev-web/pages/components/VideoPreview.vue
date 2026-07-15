<script setup lang="ts">
/**
 * VideoPreview — Custom Video Player (ported from _02_dashboard_client)
 * =====================================================================
 * Tujuan: Preview hasil render video langsung di dashboard.
 * Masalah: ResultPanel hanya tampilkan metadata, tidak ada video preview.
 * Solusi: Port VideoPlayer dari dashboard_client, adaptasi ke cosmos theme.
 */
import { ref, computed, onUnmounted } from 'vue';
import { NIcon, NButton } from 'naive-ui';
import {
  PlayOutline,
  PauseOutline,
  RefreshOutline,
  DownloadOutline,
  VolumeHighOutline,
  VolumeMuteOutline,
} from '@vicons/ionicons5';

const props = withDefaults(defineProps<{
  src: string;
  title?: string;
  downloadUrl?: string;
  autoplay?: boolean;
}>(), {
  autoplay: false,
});

const emit = defineEmits<{
  ended: [];
  error: [error: Error];
  download: [];
}>();

const videoRef = ref<HTMLVideoElement | null>(null);
const isPlaying = ref(false);
const currentTime = ref(0);
const duration = ref(0);
const isLoading = ref(true);
const hasError = ref(false);
const isMuted = ref(true);

const progress = computed(() => {
  if (duration.value === 0) return 0;
  return (currentTime.value / duration.value) * 100;
});

const formatTime = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
};

function togglePlay() {
  if (!videoRef.value) return;
  if (isPlaying.value) {
    videoRef.value.pause();
  } else {
    videoRef.value.play();
  }
}

function toggleMute() {
  if (!videoRef.value) return;
  isMuted.value = !isMuted.value;
  videoRef.value.muted = isMuted.value;
}

function seekTo(event: MouseEvent) {
  if (!videoRef.value || !duration.value) return;
  const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
  const percent = (event.clientX - rect.left) / rect.width;
  videoRef.value.currentTime = percent * duration.value;
}

function restart() {
  if (videoRef.value) {
    videoRef.value.currentTime = 0;
    videoRef.value.play();
  }
}

function handleDownload() {
  if (props.downloadUrl) {
    const a = document.createElement('a');
    a.href = props.downloadUrl;
    a.download = props.title || 'render-output.mp4';
    a.click();
  }
  emit('download');
}

const handleTimeUpdate = () => { if (videoRef.value) currentTime.value = videoRef.value.currentTime; };
const handleLoadedMetadata = () => { if (videoRef.value) { duration.value = videoRef.value.duration; isLoading.value = false; } };
const handlePlay = () => { isPlaying.value = true; };
const handlePause = () => { isPlaying.value = false; };
const handleEnded = () => { isPlaying.value = false; emit('ended'); };
const handleError = () => { hasError.value = true; isLoading.value = false; emit('error', new Error('Failed to load video')); };

onUnmounted(() => { if (videoRef.value) videoRef.value.pause(); });
</script>

<template>
  <div class="video-preview rounded-xl overflow-hidden border border-[#1e2030] bg-black/40">
    <!-- Title Bar -->
    <div v-if="title" class="px-3 py-2 border-b border-[#1e2030] flex items-center justify-between bg-[#12141c]">
      <span class="text-xs font-semibold text-slate-300 truncate">🎬 {{ title }}</span>
      <n-button v-if="downloadUrl" size="tiny" type="primary" quaternary @click="handleDownload">
        <template #icon><n-icon size="12"><DownloadOutline /></n-icon></template>
        Download
      </n-button>
    </div>

    <!-- Loading State -->
    <div v-if="isLoading" class="flex flex-col items-center justify-center py-16 text-slate-500 gap-3">
      <div class="w-8 h-8 border-2 border-[#1e2030] border-t-indigo-400 rounded-full animate-spin"></div>
      <span class="text-xs">Memuat video...</span>
    </div>

    <!-- Error State -->
    <div v-else-if="hasError" class="flex flex-col items-center justify-center py-16 text-slate-500 gap-3">
      <span class="text-2xl">⚠️</span>
      <span class="text-xs text-rose-400">Gagal memuat video</span>
    </div>

    <!-- Video Container -->
    <div class="relative group" :class="{ 'h-0 overflow-hidden': isLoading || hasError }">
      <video
        ref="videoRef"
        :src="src"
        :autoplay="autoplay"
        :muted="isMuted"
        playsinline
        @timeupdate="handleTimeUpdate"
        @loadedmetadata="handleLoadedMetadata"
        @play="handlePlay"
        @pause="handlePause"
        @ended="handleEnded"
        @error="handleError"
        class="w-full block"
      />

      <!-- Controls Overlay -->
      <div class="absolute bottom-0 left-0 right-0 bg-linear-to-t from-black/80 to-transparent p-3 pt-8
                  opacity-0 group-hover:opacity-100 transition-opacity duration-200">
        <!-- Progress Bar -->
        <div class="cursor-pointer py-1.5 mb-1" @click="seekTo">
          <div class="h-1 bg-white/20 rounded-full overflow-hidden">
            <div class="h-full bg-indigo-400 rounded-full transition-[width] duration-100" :style="{ width: `${progress}%` }"></div>
          </div>
        </div>

        <!-- Control Buttons -->
        <div class="flex items-center gap-2">
          <button @click="togglePlay" class="text-white hover:text-indigo-300 transition-colors cursor-pointer">
            <n-icon size="20"><component :is="isPlaying ? PauseOutline : PlayOutline" /></n-icon>
          </button>
          <button @click="restart" class="text-white/60 hover:text-white transition-colors cursor-pointer">
            <n-icon size="16"><RefreshOutline /></n-icon>
          </button>
          <button @click="toggleMute" class="text-white/60 hover:text-white transition-colors cursor-pointer">
            <n-icon size="16"><component :is="isMuted ? VolumeMuteOutline : VolumeHighOutline" /></n-icon>
          </button>
          <span class="text-[10px] font-mono text-white/60 flex-1 text-right">
            {{ formatTime(currentTime) }} / {{ formatTime(duration) }}
          </span>
          <button v-if="downloadUrl" @click="handleDownload" class="text-white/60 hover:text-emerald-400 transition-colors cursor-pointer">
            <n-icon size="16"><DownloadOutline /></n-icon>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
