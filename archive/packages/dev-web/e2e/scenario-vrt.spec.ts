import { test, expect } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

// Direktori output state mock JSON dari Pytest
// Akan diisi oleh bash orchestrator test_unified.sh
const SCENARIO_STATE_DIR = process.env.VRT_SCENARIO_DIR || path.join(__dirname, '..', '..', '..', '..', 'tests', '_02_scenario', '.scenario_outputs');

/**
 * Playwright Visual Regression Testing (VRT) Bridge
 * =================================================
 * Script ini menjembatani 105 skenario Python backend dengan browser Chrome.
 * Ia membaca JSON state yang di-dump oleh Pytest, lalu me-load-nya ke
 * UI Player di frontend, lalu mengambil *screenshot* untuk menjamin
 * regresi visual secara end-to-end tidak tembus.
 */
test.describe('Scenario Tests VRT Bridge (105 Python Scenarios)', () => {
  
  // 1. Baca isi folder output dari eksekusi backend Pytest
  // Jika folder tidak ada atau kosong (karena run terpisah), skip test ini.
  let scenarioFiles: string[] = [];
  try {
    if (fs.existsSync(SCENARIO_STATE_DIR)) {
      scenarioFiles = fs.readdirSync(SCENARIO_STATE_DIR).filter(f => f.endsWith('.json'));
    }
  } catch (e) {
    console.warn('⚠️ Gagal membaca folder SCENARIO_STATE_DIR', e);
  }

  // Jika folder kosong, buat satu test dummy agar runner tidak error
  if (scenarioFiles.length === 0) {
    test.skip('Tidak ada data scenario state (.json) dari backend backend yang ditemukan. Melewati VRT loop.', async () => {
      // Skipped
    });
    return;
  }

  // 2. Loop secara dinamis untuk SETIAP skenario (Dynamic Tests generation dalam Playwright)
  // Menghasilkan ~105 blok 'test()' untuk dieksekusi oleh Chrome Playwright
  for (const filename of scenarioFiles) {
    const scenarioName = path.parse(filename).name; // contoh: 'composite_dark_overlay_01'
    
    test(`Visual Regression Test untuk skenario: ${scenarioName}`, async ({ page }) => {
      
      const jsonPath = path.join(SCENARIO_STATE_DIR, filename);
      const scenarioData = JSON.parse(fs.readFileSync(jsonPath, 'utf-8'));

      // 3. Masuki halaman preview khusus di Dashboard yang disiapkan untuk VRT rendering
      // Misal endpoint: http://localhost:5173/vrt-preview
      await page.goto('/vrt-preview');

      // 4. Injeksi data kompisisi hasil backend ke dalam window/UI state Frontend
      // Front-end Player.vue (atau komponen preview sejenis) di desain mengambil state
      // window.__VRT_INJECTED_STATE__ saat mode testing
      await page.evaluate((data) => {
        (window as any).__VRT_INJECTED_STATE__ = data;
        // Trigger event custom agar app tahu data sudah masuk
        window.dispatchEvent(new Event('vrt-data-ready'));
      }, scenarioData);

      // 5. Tunggu komponen frontend selesai me-render state 
      // Cek apakah elemen indikator "ready" sudah nampak.
      await expect(page.locator('.vrt-render-complete-indicator')).toBeAttached({ timeout: 10000 });

      // 6. Ambil screenshot penuh komponen preview
      // dan bandingkan dengan baseline yang tersimpan sebelumnya di __snapshots__
      // Pada saat perintah `npx playwright test --update-snapshots` dijalankan pertama kali, 
      // Playwright akan otomatis meng-generate baseline images untuk ke-105 skenario ini.
      const previewArea = page.locator('.video-preview-vrt-container');
      await expect(previewArea).toHaveScreenshot(`${scenarioName}-baseline.png`, {
        maxDiffPixels: 15, // Toleransi minor 15 piksel untuk anti-aliasing text
        threshold: 0.2,    // Sensitivitas perbandingan RGB
      });
      
    });
  }
});
