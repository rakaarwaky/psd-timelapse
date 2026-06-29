/**
 * Tujuan: Menyediakan definisi tipe TypeScript untuk lingkungan Vite.
 * Masalah: TypeScript perlu memahami variabel environment kustom dan mengimpor file non-JS seperti .vue dengan benar.
 * Solusi: Deklarasi modul untuk file .vue dan interface ImportMetaEnv untuk mendukung IntelliSense pada variabel lingkungan.
 */
/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}

interface ImportMetaEnv {
  readonly VITE_API_URL: string
  // more env variables...
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
