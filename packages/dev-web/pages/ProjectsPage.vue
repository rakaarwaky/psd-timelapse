<script setup lang="ts">
/**
 * ProjectsPage — Project Management
 * ===================================
 * Tujuan: CRUD management untuk PSD Timelapse projects.
 * Masalah: Inline di MissionControl.vue (L115-L150) tanpa fungsionalitas CRUD.
 * Solusi: Full CRUD page dengan typed projectService.
 */
import { ref, onMounted } from 'vue';
import { NButton, NIcon, NTag, useMessage, useDialog } from 'naive-ui';
import { AddOutline } from '@vicons/ionicons5';
import { projectService, type RenderJob } from '@/shared/api/services';

const message = useMessage();
const dialog = useDialog();
const projects = ref<RenderJob[]>([]);
const loading = ref(true);

async function fetchProjects() {
  loading.value = true;
  try {
    projects.value = await projectService.listProjects();
  } catch {
    message.error('Gagal memuat projects');
  } finally {
    loading.value = false;
  }
}

async function createProject() {
  const name = `Project ${new Date().toLocaleString('id-ID')}`;
  try {
    await projectService.createProject({ name, description: 'Created from Dashboard' });
    message.success('Project dibuat!');
    await fetchProjects();
  } catch (e: any) {
    message.error(e.message || 'Gagal membuat project');
  }
}

function confirmDelete(proj: RenderJob) {
  dialog.warning({
    title: 'Hapus Job',
    content: `Yakin hapus "${proj.project_name}"?`,
    positiveText: 'Hapus',
    negativeText: 'Batal',
    onPositiveClick: async () => {
      try {
        await projectService.deleteProject(proj.id);
        message.success('Project dihapus');
        await fetchProjects();
      } catch (e: any) {
        message.error(e.message || 'Gagal menghapus');
      }
    },
  });
}

function formatDate(dt: string) {
  try { return new Date(dt).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric' }); }
  catch { return dt; }
}

onMounted(fetchProjects);
</script>

<template>
  <div class="p-6 space-y-4">
    <div class="flex items-center justify-between">
      <div class="text-sm text-slate-400">Manage your PSD Timelapse projects</div>
      <n-button type="primary" size="small" @click="createProject">
        <template #icon><n-icon><AddOutline /></n-icon></template>New Project
      </n-button>
    </div>

    <div class="bg-cosmos-bg border border-cosmos-panel rounded-xl overflow-hidden">
      <table class="w-full text-sm">
        <thead>
          <tr class="border-b border-cosmos-panel text-[10px] text-slate-500 uppercase tracking-widest">
            <th class="px-4 py-3 text-left">Name</th>
            <th class="px-4 py-3 text-left">Status</th>
            <th class="px-4 py-3 text-left">Description</th>
            <th class="px-4 py-3 text-left">Created</th>
            <th class="px-4 py-3 text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="5" class="px-4 py-12 text-center text-slate-600 italic">
              <div class="animate-pulse">Loading projects...</div>
            </td>
          </tr>
          <tr v-else-if="projects.length === 0">
            <td colspan="5" class="px-4 py-12 text-center text-slate-600 italic">No projects yet. Create one to get started.</td>
          </tr>
          <tr v-for="proj in projects" :key="proj.id" class="border-b border-cosmos-panel/50 hover:bg-cosmos-panel/30 transition-colors">
            <td class="px-4 py-3 font-semibold text-slate-200">{{ proj.project_name }}</td>
            <td class="px-4 py-3">
              <n-tag size="tiny" :type="proj.status === 'completed' || proj.status === 'finished' ? 'success' : proj.status === 'started' ? 'info' : 'default'" :bordered="false">{{ proj.status }}</n-tag>
            </td>
            <td class="px-4 py-3 text-slate-400 text-xs truncate max-w-48">{{ proj.id || '—' }}</td>
            <td class="px-4 py-3 text-slate-500 text-xs">{{ formatDate(proj.created_at) }}</td>
            <td class="px-4 py-3 text-right">
              <n-button size="tiny" quaternary type="error" @click="confirmDelete(proj)">Delete</n-button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
