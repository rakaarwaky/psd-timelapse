<script setup lang="ts">
import { ref, onMounted, watch } from 'vue';

interface Layer {
  id: string;
  name: string;
  x: number;
  y: number;
  width: number;
  height: number;
  visible: boolean;
  color?: string;
}

const props = defineProps<{
  layers: Layer[];
  width?: number;
  height?: number;
}>();

const emit = defineEmits(['update:layers']);

const canvasRef = ref<HTMLCanvasElement | null>(null);
const ctx = ref<CanvasRenderingContext2D | null>(null);
const isDragging = ref(false);
const draggedLayerId = ref<string | null>(null);
const dragOffset = ref({ x: 0, y: 0 });

const canvasWidth = props.width || 1280;
const canvasHeight = props.height || 720;

function initCanvas() {
  if (canvasRef.value) {
    ctx.value = canvasRef.value.getContext('2d');
    draw();
  }
}

function draw() {
  if (!ctx.value) return;

  // Clear
  ctx.value.clearRect(0, 0, canvasWidth, canvasHeight);

  // Draw Background Grid
  drawGrid();

  // Draw Layers
  props.layers.forEach((layer) => {
    if (!layer.visible) return;
    drawLayer(layer);
  });
}

function drawGrid() {
  if (!ctx.value) return;
  ctx.value.strokeStyle = '#2d2d30';
  ctx.value.lineWidth = 1;

  const step = 40;
  for (let x = 0; x <= canvasWidth; x += step) {
    ctx.value.beginPath();
    ctx.value.moveTo(x, 0);
    ctx.value.lineTo(x, canvasHeight);
    ctx.value.stroke();
  }
  for (let y = 0; y <= canvasHeight; y += step) {
    ctx.value.beginPath();
    ctx.value.moveTo(0, y);
    ctx.value.lineTo(canvasWidth, y);
    ctx.value.stroke();
  }
}

function drawLayer(layer: Layer) {
  if (!ctx.value) return;

  const isSelected = draggedLayerId.value === layer.id;

  // Shadow
  ctx.value.shadowBlur = isSelected ? 20 : 10;
  ctx.value.shadowColor = 'rgba(0, 0, 0, 0.5)';

  // Fill
  ctx.value.fillStyle = layer.color || 'rgba(64, 150, 255, 0.2)';
  ctx.value.fillRect(layer.x, layer.y, layer.width, layer.height);

  // Stroke
  ctx.value.strokeStyle = isSelected ? '#4096ff' : '#4a4a4d';
  ctx.value.lineWidth = isSelected ? 3 : 1;
  ctx.value.strokeRect(layer.x, layer.y, layer.width, layer.height);

  // Label
  ctx.value.shadowBlur = 0;
  ctx.value.fillStyle = '#ffffff';
  ctx.value.font = '12px Inter, sans-serif';
  ctx.value.fillText(layer.name, layer.x + 5, layer.y + 15);
}

function handleMouseDown(e: MouseEvent) {
  const rect = canvasRef.value?.getBoundingClientRect();
  if (!rect) return;

  const x = e.clientX - rect.left;
  const y = e.clientY - rect.top;

  // Find layer clicked (reverse order for top-most)
  const clickedLayer = [...props.layers].reverse().find(l => 
    x >= l.x && x <= l.x + l.width && y >= l.y && y <= l.y + l.height
  );

  if (clickedLayer) {
    isDragging.value = true;
    draggedLayerId.value = clickedLayer.id;
    dragOffset.value = {
      x: x - clickedLayer.x,
      y: y - clickedLayer.y
    };
    draw();
  }
}

function handleMouseMove(e: MouseEvent) {
  if (!isDragging.value || !draggedLayerId.value) return;

  const rect = canvasRef.value?.getBoundingClientRect();
  if (!rect) return;

  const x = e.clientX - rect.left;
  const y = e.clientY - rect.top;

  const updatedLayers = props.layers.map(l => {
    if (l.id === draggedLayerId.value) {
      return {
        ...l,
        x: x - dragOffset.value.x,
        y: y - dragOffset.value.y
      };
    }
    return l;
  });

  emit('update:layers', updatedLayers);
  draw();
}

function handleMouseUp() {
  isDragging.value = false;
  draggedLayerId.value = null;
  draw();
}

onMounted(() => {
  initCanvas();
});

watch(() => props.layers, () => {
  draw();
}, { deep: true });
</script>

<template>
  <div class="canvas-container relative bg-cosmos-bg border border-cosmos-panel rounded-xl overflow-hidden shadow-2xl">
    <div class="canvas-header absolute top-0 left-0 right-0 p-3 flex items-center justify-between bg-black/40 backdrop-blur-md z-10 border-b border-cosmos-panel">
        <div class="flex items-center gap-2">
            <div class="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></div>
            <span class="text-xs font-medium text-slate-300 tracking-wider uppercase">Interactive Canvas Preview</span>
        </div>
        <div class="text-[10px] text-slate-500 font-mono">{{ canvasWidth }} x {{ canvasHeight }} px</div>
    </div>
    
    <canvas 
      ref="canvasRef" 
      :width="canvasWidth" 
      :height="canvasHeight"
      @mousedown="handleMouseDown"
      @mousemove="handleMouseMove"
      @mouseup="handleMouseUp"
      @mouseleave="handleMouseUp"
      class="block w-full h-auto cursor-crosshair"
    ></canvas>

    <div class="absolute bottom-4 left-4 right-4 pointer-events-none">
        <div class="bg-black/60 backdrop-blur-sm border border-white/5 rounded-lg p-2 text-[10px] text-slate-400 max-w-50">
            💡 Klik dan seret layer untuk mengatur posisi awal animasi drag-and-drop.
        </div>
    </div>
  </div>
</template>

<style scoped>
.canvas-container {
  aspect-ratio: 16/9;
  background: radial-gradient(circle at center, #1e1e20 0%, #121214 100%);
}
</style>
