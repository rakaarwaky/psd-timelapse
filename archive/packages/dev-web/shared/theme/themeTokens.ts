/**
 * Tujuan: Definisi token desain global (warna, border, typography) untuk UI.
 * Masalah: Nilai desain harus sinkron antara CSS dan logika JavaScript/Vue untuk menjaga konsistensi visual.
 * Solusi: Objek TOKENS yang menyimpan nilai konstanta desain yang mencerminkan sistem desain AES.
 *
 * Design Token Constants
 * Mirrors values from styles/design-tokens.css
 */
export const TOKENS = {
  canvas: {
    base: '#0f172a',
    surface: '#1e293b',
    elevated: '#334155',
  },
  content: {
    primary: '#f1f5f9',
    secondary: '#94a3b8',
    muted: '#64748b',
  },
  status: {
    info: '#3b82f6',
    success: '#10b981',
    warning: '#f59e0b',
    danger: '#ef4444',
  },
  border: {
    subtle: 'rgba(255, 255, 255, 0.06)',
    default: '#27272a',
    emphasis: '#52525b',
  },
} as const;
