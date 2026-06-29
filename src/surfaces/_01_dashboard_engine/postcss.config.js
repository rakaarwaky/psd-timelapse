/**
 * Tujuan: Menyediakan konfigurasi PostCSS untuk pemrosesan CSS.
 * Masalah: Fitur-fitur CSS modern dan Tailwind CSS membutuhkan transformasi untuk kompatibilitas browser dan optimasi bundle.
 * Solusi: Mengintegrasikan plugin @tailwindcss/postcss dan autoprefixer dalam alur kerja pemrosesan gaya.
 */
export default {
  plugins: {
    '@tailwindcss/postcss': {},
    autoprefixer: {},
  },
}
