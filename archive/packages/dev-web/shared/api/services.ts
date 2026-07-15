/**
 * Tujuan: Definisi service layer untuk semua entitas domain (proyek, render, media, dll).
 * Masalah: Logika pemanggilan API tersebar dan sulit dikelola jika tidak dibungkus dalam service objek yang terstruktur.
 * Solusi: Mengekspor berbagai objek service (authService, projectService, dll) yang memetakan fungsi aplikasi ke endpoint backend.
 *
 * API Services
 * ============
 * Centralized API service layer for all backend interactions.
 */

import http, { ApiError } from './http';

// Types
export interface SystemHealth {
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  status: 'healthy' | 'warning' | 'critical';
  uptime: number;
}

export interface PreflightCheck {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'passed' | 'failed' | 'skipped';
  message?: string;
  duration?: number;
}

export interface RenderJob {
  id: string;
  project_name: string;
  status: 'queued' | 'started' | 'completed' | 'finished' | 'failed' | 'pending' | 'processing';
  progress: number;
  output_path?: string;
  render_config?: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface MediaFile {
  name: string;
  path: string;
  type: 'file' | 'directory';
  size?: number;
  modified?: string;
  thumbnail?: string;
}

export interface TestResult {
  id: string;
  name: string;
  status: 'passed' | 'failed' | 'skipped';
  duration: number;
  message?: string;
}

// Auth Types
export interface User {
  user_id: number;
  username: string;
  email: string;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface RegisterCredentials {
  username: string;
  email: string;
  password: string;
}

// Project Types
export interface Project {
  id: number;
  user_id: number;
  name: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  name: string;
  description?: string;
}

export interface ProjectUpdate {
  name?: string;
  description?: string;
}

export interface Media {
  id: number;
  project_id: number;
  file_name: string;
  file_path: string;
  file_size: number;
  file_type: string;
  uploaded_at: string;
}

// Auth Service
export const authService = {
  async login(credentials: LoginCredentials): Promise<AuthTokens> {
    return http.post<AuthTokens>('/auth/login', credentials);
  },

  async register(credentials: RegisterCredentials): Promise<User> {
    return http.post<User>('/auth/register', credentials);
  },

  async refreshToken(): Promise<AuthTokens> {
    const refreshToken = localStorage.getItem('refresh_token');
    return http.post<AuthTokens>('/auth/refresh', { refresh_token: refreshToken });
  },

  async logout(): Promise<{ message: string }> {
    await http.post<{ message: string }>('/auth/logout');
    this.clearTokens();
    return { message: 'Logged out successfully' };
  },

  async getCurrentUser(): Promise<User> {
    return http.get<User>('/auth/me');
  },

  saveTokens(tokens: AuthTokens): void {
    localStorage.setItem('auth_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);
  },

  getToken(): string | null {
    return localStorage.getItem('auth_token');
  },

  clearTokens(): void {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('refresh_token');
  },

  isAuthenticated(): boolean {
    return !!this.getToken();
  },
};

// Project / Jobs Service
export const projectService = {
  async listProjects(): Promise<RenderJob[]> {
    return http.get<RenderJob[]>(`/jobs`);
  },

  async getProject(projectId: string): Promise<RenderJob> {
    return http.get<RenderJob>(`/jobs/${projectId}`);
  },

  async createProject(data: ProjectCreate): Promise<Project> {
    return http.post<Project>('/jobs', data);
  },

  async updateProject(projectId: string, data: ProjectUpdate): Promise<Project> {
    return http.put<Project>(`/jobs/${projectId}`, data);
  },

  async deleteProject(projectId: string): Promise<{ message: string }> {
    return http.delete<{ message: string }>(`/jobs/${projectId}`);
  },

  async getProjectMedia(projectId: string): Promise<Media[]> {
    return http.get<Media[]>(`/jobs/${projectId}/media`);
  },

  async getProjectRenders(): Promise<RenderJob[]> {
    // We now just fetch all jobs and filter on the component side for MVP
    return http.get<RenderJob[]>(`/jobs`);
  },
};

// System Service
export const systemService = {
  async getHealth(): Promise<Record<string, unknown>> {
    return http.get<Record<string, unknown>>('/health');
  },

  async getMetrics(): Promise<Record<string, unknown>> {
    return http.get<Record<string, unknown>>('/system/metrics');
  },

  async getTelemetry(): Promise<Record<string, unknown>> {
    return http.get<Record<string, unknown>>('/system/telemetry');
  },

  async getReadiness(): Promise<{ status: string; db: unknown }> {
    return http.get<{ status: string; db: unknown }>('/system/ready');
  },

  async shutdown(): Promise<void> {
    return http.post('/system/shutdown');
  },
};

// Preflight Service
export const preflightService = {
  async runChecks(): Promise<PreflightCheck[]> {
    return http.post<PreflightCheck[]>('/preflight/run');
  },

  async getStatus(): Promise<PreflightCheck[]> {
    return http.get<PreflightCheck[]>('/preflight/status');
  },

  async skipCheck(id: string): Promise<void> {
    return http.post(`/preflight/skip/${id}`);
  },
};

// Render Service
export const renderService = {
  async createJob(projectId: string, psdPath: string, config?: Record<string, unknown>): Promise<RenderJob> {
    return http.post<RenderJob>('/upload', { project_id: projectId, psd_path: psdPath, ...(config || {}) });
  },

  async getProgress(id: string): Promise<{
    status: string;
    state: string;
    current_frame: number;
    total_frames: number;
    progress_percent: number;
    message: string;
  }> {
    return http.get(`/jobs/${id}`);
  },

  async downloadJob(id: string): Promise<Blob> {
    const job = await http.get<{download_url?: string}>(`/jobs/${id}/download`);
    const url = job.download_url;
    if (!url) throw new ApiError(404, 'Render download URL not available');
    
    const response = await fetch(url);
    if (!response.ok) throw new ApiError(response.status, 'Failed to download rendered video');
    return response.blob();
  },

  async getJob(id: string): Promise<RenderJob> {
    return http.get<RenderJob>(`/jobs/${id}`);
  },

  async cancelJob(id: string): Promise<void> {
    return http.post(`/jobs/${id}/stop`);
  },

  async getDownloadUrl(id: string): Promise<string> {
    const job = await http.get<{ download_url?: string; video_file_uri?: string }>(`/jobs/${id}/download`);
    return job.download_url || job.video_file_uri || '';
  },

  async deleteJob(id: string): Promise<void> {
    return http.delete(`/jobs/${id}`);
  },
};

// Media Service
export const mediaService = {
  async listFiles(path: string = '/'): Promise<MediaFile[]> {
    return http.get<MediaFile[]>(`/media/list?path=${encodeURIComponent(path)}`);
  },

  async uploadFile(file: File, config?: Record<string, any>): Promise<{ message: string, job_id: string, is_remote?: boolean }> {
    const formData = new FormData();
    formData.append('file', file);
    if (config) {
      formData.append('render_config', JSON.stringify(config));
    }
    
    // Direct fetch needed for FormData as http wrapper assumes JSON content-type by default
    const baseUrl = import.meta.env.VITE_API_BASE_URL || '/api';
    const response = await fetch(`${baseUrl}/upload`, {
      method: 'POST',
      body: formData,
      headers: {
        ...(localStorage.getItem('auth_token') ? { Authorization: `Bearer ${localStorage.getItem('auth_token')}` } : {})
      }
    });
    
    if (!response.ok) {
        let msg = 'Upload failed';
        try { const err = await response.json(); msg = err.detail || msg; } catch(e) {}
        throw new ApiError(response.status, msg);
    }
    
    return response.json();
  },

  async getFile(path: string): Promise<Blob> {
    const response = await fetch(
      `${import.meta.env.VITE_API_BASE_URL}/media/content/${encodeURIComponent(path)}`
    );
    if (!response.ok) throw new ApiError(response.status, 'Failed to get file');
    return response.blob();
  },
};

// Test Service
export const testService = {
  async runTests(suite?: string): Promise<TestResult[]> {
    return http.post<TestResult[]>('/tests/run', { suite });
  },

  async getResults(): Promise<TestResult[]> {
    return http.get<TestResult[]>('/tests/results');
  },

  async getCoverage(): Promise<Record<string, unknown>> {
    return http.get<Record<string, unknown>>('/tests/coverage');
  },
};

// Tools Service
export const toolsService = {
  async executeTool(toolId: string, params?: Record<string, unknown>): Promise<unknown> {
    return http.post(`/tools/${toolId}/execute`, { params });
  },

  async getTools(): Promise<Array<{ id: string; name: string; description: string }>> {
    return http.get('/tools');
  },
};

export { ApiError };
