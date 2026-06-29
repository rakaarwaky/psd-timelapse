/**
 * Tujuan: Konfigurasi sistem desain Tailwind CSS yang disesuaikan untuk AES.
 * Masalah: Dibutuhkan pemetaan token desain kustom ke utilitas CSS untuk mempermudah pengembangan UI yang konsisten secara visual.
 * Solusi: Mendefinisikan palet warna canvas, content, status, dan border yang terhubung ke variabel CSS global.
 */
export default {
  theme: {
    extend: {
      colors: {
        // Semantic Neuro-DevOps System (Mapped to CSS Variables)
        canvas: {
          base: 'var(--canvas-base)',       // #0f172a
          surface: 'var(--canvas-surface)', // #1e293b
          elevated: 'var(--canvas-elevated)',// #334155
        },
        content: {
          primary: 'var(--content-primary)',  // #f1f5f9
          secondary: 'var(--content-secondary)',// #94a3b8
          muted: 'var(--content-muted)',      // #64748b
        },
        status: {
          info: 'var(--status-info)',
          success: 'var(--status-success)',
          warning: 'var(--status-warning)',
          danger: 'var(--status-danger)',
          system: 'var(--status-system)',
        },
        border: {
          default: 'var(--border-default)',
          emphasis: 'var(--border-emphasis)',
        },

        // Legacy/Cosmos Palette Compatibility Layer
        // (Maintaining backward compatibility while enforcing new tokens)
        cosmos: {
          bg: 'var(--canvas-base)',
          panel: 'var(--canvas-surface)',
          border: 'var(--border-default)',
          text: {
            main: 'var(--content-primary)',
            muted: 'var(--content-secondary)',
            faint: 'var(--content-muted)',
          },
          // ACCENT (Hanya 1 Warna Utama untuk interaksi)
          accent: 'var(--status-info)',   // Sky-400 -> Blue-500 equivalent
          accentHover: '#0ea5e9',         // Keep strictly defined for now or var(--status-info-hover) if existed
        }
      },
      // Jarak yang konsisten (Grid System)
      spacing: {
        'panel': '1.5rem', // Padding standar dalam kartu (24px)
      }
    }
  },
  plugins: [],
}
