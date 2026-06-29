<!--
Tujuan: Menyediakan dokumentasi API interaktif (OpenAPI) di dalam dashboard.
Masalah: Developer membutuhkan referensi cepat untuk endpoint API tanpa meninggalkan aplikasi.
Solusi: Mengambil openapi.json dari backend dan merendernya menjadi penjelajah endpoint yang terstruktur.
-->
<template>
  <div class="h-full flex w-full overflow-hidden bg-[#0b1121] font-sans">
    
    <template v-if="apiSchema">
      <!-- Left Sidebar: Explorer Tree (Master) -->
      <div class="w-64 border-r border-cosmos-panel flex flex-col shrink-0 bg-cosmos-bg/50">
        <div class="px-4 py-3 flex items-center gap-2 shadow-sm shrink-0">
          <span class="text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
            <n-icon size="14"><FolderOpenOutline /></n-icon> Controllers
          </span>
          <span class="ml-auto text-[9px] font-mono text-indigo-400 bg-indigo-500/10 px-1.5 py-0.5 rounded shadow-sm border border-indigo-500/20">
            {{ parsedEndpoints.length }}
          </span>
        </div>
        
        <div class="flex-1 overflow-y-auto custom-scrollbar px-2 pb-4">
          <div v-for="tag in sortedTags" :key="tag" class="mt-4">
            <div class="flex items-center gap-2 px-2 mb-1.5 cursor-pointer group select-none">
              <n-icon size="12" class="text-slate-500 group-hover:text-slate-300 transition-colors"><ChevronDownOutline /></n-icon>
              <span class="text-[9px] font-black text-slate-500 group-hover:text-slate-300 uppercase tracking-widest transition-colors">{{ tag }}</span>
            </div>
            
            <div class="space-y-[1px]">
              <button 
                v-for="ep in endpointsByTag(tag)" 
                :key="ep.path + ep.method"
                @click="selectedEndpoint = ep"
                :class="[
                  'w-full text-left px-2 py-1.5 rounded flex items-center gap-2 group transition-all duration-100',
                  selectedEndpoint === ep 
                    ? 'bg-indigo-500/20 shadow-[inset_2px_0_0_0_rgba(99,102,241,1)] text-indigo-300' 
                    : 'hover:bg-cosmos-panel text-slate-400 hover:text-slate-200'
                ]"
              >
                <div :class="['text-[8px] font-black uppercase w-8 text-center shrink-0', getMethodTextColor(ep.method)]">
                  {{ ep.method }}
                </div>
                <div :class="['text-[10px] font-mono truncate', selectedEndpoint === ep ? 'font-bold' : '']">
                  {{ formatPathForTree(ep.path) }}
                </div>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Right Main Area: Editor Detail (Detail) -->
      <div class="flex-1 overflow-y-auto custom-scrollbar flex flex-col relative bg-[#0b0c10]">
        <template v-if="selectedEndpoint">
          
          <!-- Editor Tabs Bar -->
          <div class="h-10 border-b border-cosmos-panel flex items-end bg-cosmos-bg/80 shrink-0 px-2 sticky top-0 z-10 backdrop-blur pl-4">
            <div class="flex items-center gap-2 px-4 py-1.5 bg-[#0b0c10] border-t border-l border-r border-[#1e293b] rounded-t-md shadow-sm border-b border-b-indigo-500 relative translate-y-[1px]">
              <n-icon size="14" :class="getMethodTextColor(selectedEndpoint.method)"><DocumentTextOutline /></n-icon>
              <span class="font-mono text-xs text-slate-200 tracking-tight">{{ selectedEndpoint.method.toUpperCase() }} {{ formatPathForTab(selectedEndpoint.path) }}</span>
            </div>
          </div>

          <!-- Document Content -->
          <div class="p-8 max-w-4xl">
            <div class="flex items-start gap-4 mb-6">
              <div :class="[
                  'px-3 py-1.5 rounded text-[11px] font-black tracking-widest uppercase border shrink-0 mt-1',
                  getMethodColor(selectedEndpoint.method)
                ]">
                {{ selectedEndpoint.method }}
              </div>
              <div>
                <h1 class="text-xl font-mono text-slate-100 font-bold mb-2">{{ selectedEndpoint.path }}</h1>
                <p class="text-sm text-slate-400 italic">{{ selectedEndpoint.summary }}</p>
              </div>
            </div>

            <div v-if="selectedEndpoint.description" class="bg-cosmos-bg/50 border border-cosmos-panel p-4 rounded-lg mb-8 text-sm text-slate-300 leading-relaxed shadow-inner">
              {{ selectedEndpoint.description }}
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
              <!-- Parameters Details -->
              <div>
                <h3 class="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-4 border-b border-cosmos-panel pb-2 flex items-center gap-2">
                  <n-icon><CodeSlashOutline /></n-icon> Parameters
                </h3>
                
                <div v-if="selectedEndpoint.parameters && selectedEndpoint.parameters.length > 0" class="space-y-3">
                  <div v-for="param in selectedEndpoint.parameters" :key="param.name" class="bg-cosmos-bg border border-cosmos-panel p-3 rounded shadow-sm hover:border-cosmos-text-faint transition-colors">
                    <div class="flex items-center gap-2 mb-2">
                      <span class="text-xs font-mono font-bold text-cyan-400">{{ param.name }}</span>
                      <span v-if="param.required" class="text-[9px] font-black text-rose-500 bg-rose-500/10 px-1 rounded uppercase tracking-wider">Required</span>
                      <span class="text-[9px] text-slate-500 uppercase tracking-widest bg-black/30 px-1.5 py-0.5 rounded shadow-inner ml-auto border border-white/5">{{ param.in }}</span>
                    </div>
                    <p class="text-[11px] text-slate-400 leading-snug">{{ param.description || 'No description provided for this parameter.' }}</p>
                  </div>
                </div>
                
                <div v-else class="text-xs text-slate-600 italic flex items-center gap-2 p-3 bg-white/5 rounded border border-white/5">
                  <n-icon><InformationCircleOutline /></n-icon> This endpoint takes no parameters.
                </div>
              </div>

              <!-- Responses Details -->
              <div>
                <h3 class="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-4 border-b border-cosmos-panel pb-2 flex items-center gap-2">
                  <n-icon><ServerOutline /></n-icon> Responses
                </h3>
                
                <div class="space-y-3">
                  <div v-for="(response, code) in selectedEndpoint.responses" :key="code" class="bg-cosmos-bg border border-cosmos-panel p-3 rounded shadow-sm hover:border-cosmos-text-faint transition-colors">
                    <div class="flex items-center gap-2 mb-2">
                      <div :class="[
                          'w-2 h-2 rounded-full shadow-inner ring-1 ring-black/20 shrink-0',
                          code.toString().startsWith('2') ? 'bg-emerald-500 shadow-[0_0_5px_rgba(16,185,129,0.5)]' : 
                          code.toString().startsWith('4') || code.toString().startsWith('5') ? 'bg-amber-500 shadow-[0_0_5px_rgba(245,158,11,0.5)]' : 'bg-indigo-500'
                        ]"></div>
                      <span class="text-xs font-mono font-bold text-slate-200">{{ code }}</span>
                    </div>
                    <p class="text-[11px] text-slate-400 leading-snug">{{ response.description }}</p>
                  </div>
                </div>
              </div>
            </div>

          </div>
        </template>
        
        <!-- Empty State (No file selected) -->
        <div v-else class="flex-1 flex flex-col items-center justify-center p-8 select-none">
          <n-icon size="80" class="text-cosmos-panel mb-6"><LayersOutline /></n-icon>
          <div class="text-slate-500 text-sm font-mono flex flex-col items-center space-y-2">
             <p>Select a controller to view its OpenAPI schema details.</p>
             <p class="text-[10px] uppercase tracking-widest opacity-50">Mission Control • API Reference</p>
          </div>
        </div>

      </div>
    </template>

    <!-- Loading State -->
    <div v-else class="flex-1 flex flex-col items-center justify-center p-8">
      <n-spin size="large">
        <template #icon>
           <n-icon class="text-indigo-500"><SyncOutline /></n-icon>
        </template>
      </n-spin>
      <div class="mt-4 text-slate-400 text-xs font-mono tracking-widest uppercase flex items-center gap-2">
        Scanning Engine Topology <span class="flex space-x-1"><span class="animate-bounce w-1 h-1 bg-indigo-500 rounded-full"></span><span class="animate-bounce w-1 h-1 bg-indigo-500 rounded-full" style="animation-delay: 0.1s"></span><span class="animate-bounce w-1 h-1 bg-indigo-500 rounded-full" style="animation-delay: 0.2s"></span></span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { NIcon, NSpin } from 'naive-ui';
import { 
  FolderOpenOutline, 
  ChevronDownOutline, 
  SyncOutline, 
  DocumentTextOutline,
  CodeSlashOutline,
  ServerOutline,
  InformationCircleOutline,
  LayersOutline
} from '@vicons/ionicons5';

const apiSchema = ref<any>(null);
const selectedEndpoint = ref<ParsedEndpoint | null>(null);

interface ParsedEndpoint {
  path: string;
  method: string;
  tags: string[];
  summary: string;
  description: string;
  parameters: any[];
  responses: any;
}

const parsedEndpoints = ref<ParsedEndpoint[]>([]);

onMounted(async () => {
  try {
    const isLocal = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
    const backendBase = isLocal ? 'http://localhost:8000' : window.location.origin;
    const response = await fetch(`${backendBase}/openapi.json`);
    if (!response.ok) throw new Error('Schema unavailable');
    const data = await response.json();
    apiSchema.value = data;
    const endpoints: ParsedEndpoint[] = [];
    for (const [path, methods] of Object.entries(data.paths || {})) {
      for (const [method, _details] of Object.entries(methods as Record<string, any>)) {
        const details = _details as any;
        if (['get', 'post', 'put', 'delete', 'patch'].includes(method)) {
          endpoints.push({
            path, method,
            tags: details.tags || ['default'],
            summary: details.summary || '',
            description: details.description || '',
            parameters: details.parameters || [],
            responses: details.responses || {}
          });
        }
      }
    }
    parsedEndpoints.value = endpoints;
  } catch {}
});

const sortedTags = computed(() => {
  const tags = new Set<string>();
  parsedEndpoints.value.forEach(ep => ep.tags.forEach(tag => tags.add(tag)));
  return Array.from(tags).sort();
});

const endpointsByTag = (tag: string) => parsedEndpoints.value.filter(ep => ep.tags.includes(tag));
const formatPathForTree = (fullPath: string) => { const parts = fullPath.split('/'); return parts.length > 2 ? '/' + parts.slice(-2).join('/') : fullPath; };
const formatPathForTab = (fullPath: string) => { const parts = fullPath.split('/'); return (parts.pop() || 'endpoint') + '.json'; };

const getMethodTextColor = (method: string) => {
  const colors: Record<string, string> = { get: 'text-indigo-400', post: 'text-emerald-400', put: 'text-amber-400', delete: 'text-rose-400', patch: 'text-purple-400' };
  return colors[method.toLowerCase()] || 'text-slate-300';
};

const getMethodColor = (method: string) => {
  const colors: Record<string, string> = { get: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20', post: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20', put: 'bg-amber-500/10 text-amber-400 border-amber-500/20', delete: 'bg-rose-500/10 text-rose-400 border-rose-500/20', patch: 'bg-purple-500/10 text-purple-400 border-purple-500/20' };
  return colors[method.toLowerCase()] || 'bg-[#1e293b] text-slate-300 border-[#334155]';
};
</script>

<style scoped>
.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #334155; }
</style>
