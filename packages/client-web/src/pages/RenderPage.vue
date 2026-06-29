<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { toast } from 'vue-sonner';
import { useRenderStore } from '../stores/renderStore';
import RenderProgress from '../components/RenderProgress.vue';
import VideoPlayer from '../components/VideoPlayer.vue';
import DropZone from '../components/DropZone.vue';
import RenderConfigForm from '../components/RenderConfigForm.vue';

const router = useRouter();
const renderStore = useRenderStore();
const pendingFile = ref<File | null>(null);

const handleProcess = async () => {
  if (renderStore.isProcessing || !pendingFile.value) return;
  await renderStore.startRender(pendingFile.value);
  pendingFile.value = null;
};
</script>

<template>
  <div class="max-w-3xl mx-auto animate-in fade-in slide-in-from-bottom-4 duration-500">
    <div class="flex items-center justify-between mb-8">
      <div>
        <h1 class="text-3xl font-bold tracking-tight text-white mb-2">New Timelapse</h1>
        <p class="text-[var(--color-text-normal)]">Upload a PSD file and configure rendering options.</p>
      </div>
      <button v-if="renderStore.outputPath" @click="renderStore.resetSession" class="text-sm text-[var(--color-primary)] hover:underline">
        Start Over
      </button>
    </div>

    <div class="space-y-6">
      <!-- State 1: Upload (if no file and not rendering) -->
      <DropZone 
        v-if="!pendingFile && !renderStore.isProcessing && !renderStore.outputPath" 
        @file-selected="pendingFile = $event" 
      />

      <!-- State 2: Ready & Configuring -->
      <div v-else-if="pendingFile && !renderStore.isProcessing && !renderStore.outputPath" class="space-y-6">
        <div class="card flex items-center justify-between">
          <div class="flex items-center gap-4">
            <div class="w-12 h-12 rounded bg-[#3b82f6]/20 flex items-center justify-center text-[#3b82f6]">
              <span class="material-symbols-outlined">description</span>
            </div>
            <div>
              <h3 class="font-medium text-white">{{ pendingFile.name }}</h3>
              <p class="text-xs text-[#888]">{{ (pendingFile.size / 1024 / 1024).toFixed(2) }} MB</p>
            </div>
          </div>
          <button @click="pendingFile = null" class="ui-button text-[#888] hover:text-red-400 p-2 rounded">
            <span class="material-symbols-outlined">close</span>
          </button>
        </div>

        <RenderConfigForm />

        <div class="flex justify-end pt-4">
          <button 
            @click="handleProcess" 
            :disabled="!renderStore.isServerAvailable"
            class="bg-[var(--color-primary)] hover:bg-[#258aef] text-white px-8 py-3 rounded-md font-medium shadow-lg transition-colors flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span class="material-symbols-outlined">movie_creation</span>
            Start Render
          </button>
        </div>
        <p v-if="!renderStore.isServerAvailable" class="text-center text-sm text-red-400 mt-2">
          Cannot start render. Server is disconnected.
        </p>
      </div>

      <!-- State 3: Processing -->
      <div v-else-if="renderStore.isProcessing" class="card p-8 text-center space-y-6">
        <div class="w-16 h-16 mx-auto border-4 border-[#333] border-t-[var(--color-primary)] rounded-full animate-spin"></div>
        <div>
          <h3 class="text-xl font-medium text-white mb-2">Rendering Timelapse...</h3>
          <p class="text-[#888]">This may take a few minutes depending on file complexity.</p>
        </div>
        
        <div class="text-left w-full max-w-lg mx-auto">
          <RenderProgress 
            v-if="renderStore.progress"
            :current-frame="renderStore.progress.current_frame"
            :total-frames="renderStore.progress.total_frames"
            :message="renderStore.progress.message"
            :state="renderStore.progress.state"
          />
        </div>
      </div>

      <!-- State 4: Finished -->
      <div v-else-if="renderStore.outputPath" class="card p-8 border-green-500/30 overflow-hidden relative">
        <div class="absolute top-0 left-0 w-full h-1 bg-green-500"></div>
        <div class="flex flex-col items-center text-center mb-8">
          <div class="w-16 h-16 rounded-full bg-green-500/20 text-green-400 flex items-center justify-center mb-4">
            <span class="material-symbols-outlined text-[32px]">check_circle</span>
          </div>
          <h3 class="text-2xl font-bold text-white mb-2">Rendering Complete</h3>
          <p class="text-[#888]">Your timelapse is ready.</p>
        </div>

        <div class="max-w-xl mx-auto rounded-lg overflow-hidden border border-[#333] shadow-lg mb-8">
          <VideoPlayer 
            v-if="renderStore.outputPath"
            :src="renderStore.outputPath"
            :autoplay="true"
          />
        </div>

        <div class="flex justify-center gap-4">
          <button @click="renderStore.resetSession" class="ui-button bg-[#333] hover:bg-[#444] text-white px-6 py-2.5 rounded-md font-medium transition-colors">
            Render Another
          </button>
          <button @click="router.push('/history')" class="bg-transparent border border-[#444] hover:bg-white/5 text-white px-6 py-2.5 rounded-md font-medium transition-colors">
            View History
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
