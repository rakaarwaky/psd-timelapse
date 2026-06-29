import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { toast } from 'vue-sonner';
import apiClient, { type JobResponse } from '../adapters/driven/api_client/clientClient';

export interface ProgressState {
  state: string;
  current_frame: number;
  total_frames: number;
  progress_percent: number;
  message: string;
}

export interface RenderSettings {
  width: number;
  height: number;
  fps: number;
  strategy: 'staggered' | 'sequential' | 'parallel';
  easingType: string;
  overlayStyle: string;
}

export const useRenderStore = defineStore('render', () => {
  // State
  const serverConnected = ref(false);
  const isProcessing = ref(false);
  const currentJobId = ref<string | null>(null);
  const progress = ref<ProgressState | null>(null);
  const outputPath = ref<string | null>(null);
  const currentJob = ref<JobResponse | null>(null);

  // Settings
  const settings = ref<RenderSettings>({
    width: 1920,
    height: 1080,
    fps: 30,
    strategy: 'staggered',
    easingType: 'cubic-bezier',
    overlayStyle: 'clean',
  });

  // History
  const jobHistory = ref<JobResponse[]>([]);

  // Computed
  const isServerAvailable = computed(() => serverConnected.value);

  // Actions
  async function checkServer() {
    try {
      await apiClient.checkHealth();
      serverConnected.value = true;
    } catch {
      serverConnected.value = false;
    }
  }
  
  async function loadHistory() {
    try {
      jobHistory.value = await apiClient.getJobs();
    } catch(err) {
      console.warn('Failed to load job history', err);
    }
  }

  let cleanupWs: (() => void) | null = null;

  async function startRender(file: File) {
    if(!file) {
      toast.error('No file selected');
      return;
    }
  
    isProcessing.value = true;
    progress.value = null;
    outputPath.value = null;
    currentJob.value = null;
    
    try {
      toast.info('Uploading and queuing job...');
      const reqName = file.name.replace('.psd', '');
      const result = await apiClient.uploadAndStart(file, reqName);
  
      if (!result.job_id) throw new Error('No job ID returned by server');
  
      currentJobId.value = result.job_id;
      toast.success(`Job queued: ${result.job_id}`);
  
      // Connect to global WebSocket stream
      cleanupWs = apiClient.streamProgress(
        (data) => {
          // Only process messages for our current job, or generic snapshots
          if(data.job_id && data.job_id !== currentJobId.value) return;
          
          if(data.type === 'job_progress') {
            progress.value = {
              state: 'rendering',
              current_frame: data.current_frame || 0,
              total_frames: data.total_frames || 100,
              progress_percent: data.progress || 0,
              message: 'Rendering video...',
            };
            if (data.job) currentJob.value = data.job; // Update job details if provided
          } else if(data.type === 'job_finished') {
            progress.value = {
              state: 'completed',
              current_frame: 100,
              total_frames: 100,
              progress_percent: 100,
              message: 'Done!',
            };
            outputPath.value = apiClient.getDownloadUrl(currentJobId.value!);
            if(data.job) currentJob.value = data.job;
            toast.success('Rendering complete!');
            isProcessing.value = false;
          } else if(data.type === 'job_failed') {
             progress.value = {
              state: 'error',
              current_frame: 0,
              total_frames: 100,
              progress_percent: 0,
              message: 'Failed',
            };
            if (data.job) currentJob.value = data.job; // Update job details even on failure
            toast.error('Render job failed on server.');
            isProcessing.value = false;
          }
        },
        (err) => {
           console.error('WS Error:', err);
           toast.error('Lost connection to render stream');
        }
      );
  
    } catch (err: any) {
      console.error('Processing failed:', err);
      toast.error(`Failed: ${err?.message || 'Unknown error'}`);
      isProcessing.value = false;
      currentJobId.value = null;
    }
  }

  function resetSession() {
    progress.value = null;
    outputPath.value = null;
    currentJobId.value = null;
    currentJob.value = null;
    isProcessing.value = false;
    if(cleanupWs) {
      cleanupWs();
      cleanupWs = null;
    }
  }

  return {
    serverConnected,
    isProcessing,
    currentJobId,
    currentJob,
    progress,
    outputPath,
    settings,
    jobHistory,
    isServerAvailable,
    checkServer,
    loadHistory,
    startRender,
    resetSession,
  };
});
