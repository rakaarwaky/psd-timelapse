/**
 * Tujuan: Klien API khusus untuk dashboard klien dengan arsitektur hexagonal (Driven Adapter).
 * Masalah: Komunikasi dengan server Timelapse Engine harus terisolasi dari logika UI untuk memfasilitasi pengujian dan penggantian backend.
 * Solusi: Implementasi TimelapseApiClient yang menangani health check, upload file, inisiasi render, dan streaming progres melalui WebSocket atau polling.
 *
 * API Client for Timelapse Engine backend
 * Handles communication with the Python FastAPI server
 */

// Default to /api via Vite proxy
const API_BASE = '/api';

export interface RenderRequest {
  psd_path: string;
  output_path?: string;
  width?: number;
  height?: number;
  fps?: number;
  strategy?: 'sequential' | 'parallel' | 'staggered';
}

export interface RenderResponse {
  status: string;
  message: string;
  job_id: string;      // Made required
  render_job_id?: string;
  psd_file_uri?: string;
}

export interface JobResponse {
  id: string;
  project_name: string;
  status: 'QUEUED' | 'IN_PROGRESS' | 'FINISHED' | 'FAILED';
  psd_file_uri: string;
  render_job_id?: string;
  created_at: string;
  updated_at: string;
}

export interface HealthResponse {
  status: string;
  components?: any;
}

export interface WebSocketMessage {
  type: 'snapshot' | 'job_update' | 'job_created' | 'job_progress' | 'job_finished' | 'job_failed';
  job_id?: string;
  job?: JobResponse;
  jobs?: JobResponse[];
  progress?: number;
  current_frame?: number;
  total_frames?: number;
}

class TimelapseApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE) {
    this.baseUrl = baseUrl.replace(/\/$/, '');
  }

  /**
   * Check if the API server is healthy
   */
  async checkHealth(): Promise<HealthResponse> {
    const response = await fetch(`${this.baseUrl}/system/health`);
    if (!response.ok) {
      throw new Error(`Health check failed: ${response.statusText}`);
    }
    return response.json();
  }

  /**
   * Upload a PSD file to the server and implicitly start the queue
   */
  async uploadAndStart(file: File, projectName: string = 'Untitled Project'): Promise<RenderResponse> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('project_name', projectName);

    const response = await fetch(`${this.baseUrl}/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `Upload failed: ${response.statusText}`);
    }

    return response.json();
  }

  /**
   * Get all active and past jobs
   */
  async getJobs(): Promise<JobResponse[]> {
    const response = await fetch(`${this.baseUrl}/jobs`);
    if (!response.ok) {
      throw new Error(`Failed to get jobs: ${response.statusText}`);
    }
    return response.json();
  }

  /**
   * Get details of a single job
   */
  async getJob(jobId: string): Promise<JobResponse> {
    const response = await fetch(`${this.baseUrl}/jobs/${jobId}`);
    if (!response.ok) {
      throw new Error(`Failed to get job: ${response.statusText}`);
    }
    return response.json();
  }

  /**
   * Gets the presigned URL or direct DL path for the rendered MP4
   */
  getDownloadUrl(jobId: string): string {
    return `${this.baseUrl}/jobs/${jobId}/download`;
  }

  /**
   * Stream progress via WebSocket from the global /ws/jobs endpoint
   */
  streamProgress(
    onMessage: (msg: WebSocketMessage) => void,
    onError: (error: Error) => void
  ): () => void {
    // Generate the WebSocket URL automatically based on the current domain
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    // Remove the /api suffix because the proxy maps /ws separately
    const wsBaseUrl = this.baseUrl.replace('/api', '');
    const wsUrl = `${protocol}//${window.location.host}${wsBaseUrl}/ws/jobs`;
    
    const socket = new WebSocket(wsUrl);

    socket.onopen = () => {
      console.log(`[WS] Connected to global jobs stream`);
    };

    socket.onmessage = (event) => {
      try {
        const data: WebSocketMessage = JSON.parse(event.data);
        onMessage(data);
      } catch (e) {
        console.error('[WS] Parse error:', e);
      }
    };

    socket.onerror = (event) => {
      console.error('[WS] Error:', event);
      onError(new Error('WebSocket connection error'));
    };

    socket.onclose = () => {
      console.log(`[WS] Disconnected from global jobs stream`);
    };

    // Return cleanup function
    return () => {
      if (socket.readyState === WebSocket.OPEN) {
        socket.close();
      }
    };
  }
}

// Export singleton instance
export const apiClient = new TimelapseApiClient();
export default apiClient;
