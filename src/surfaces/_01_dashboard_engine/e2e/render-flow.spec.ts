import { test, expect } from '@playwright/test';
import * as path from 'path';

test.describe('Core Render Flow (Upload → Config → Monitor → Download)', () => {

  test.beforeEach(async ({ page }) => {
    // Bypassing login for this specific test suite by setting localStorage token
    // atau login secara manual. Kita akan login manual untuk flow E2E yang lengkap.
    await page.goto('/login');
    await page.fill('input[type="text"]', 'admin');
    await page.fill('input[type="password"]', 'admin');
    await page.click('button:has-text("Sign in")');
    await expect(page).toHaveURL('/');
  });

  test('pengguna dapat menyelesaikan pipeline render sampai selesai', async ({ page }) => {
    test.setTimeout(120000); // Set timeout panjang 2 menit untuk render flow

    // 1. Navigasi ke halaman Rendering
    await page.click('text=Rendering'); 
    await expect(page).toHaveURL('/rendering');
    
    // --- STEP 1: UPLOAD ---
    await expect(page.locator('h3:has-text("Step 1: Upload PSD")')).toBeVisible();
    
    // Kita bind mock file ke file input uploader.
    // Pastikan untuk membuat dummy file test.psd di folder e2e/fixtures
    const fileChooserPromise = page.waitForEvent('filechooser');
    // Klik area dragger upload
    await page.click('.n-upload-dragger');
    const fileChooser = await fileChooserPromise;
    await fileChooser.setFiles(path.join(__dirname, 'fixtures', 'test.psd'));

    // Tunggu sampai upload selesai dan otomatis berpindah ke tab Config
    // Kita bisa mengecek apakah text Config Form (Step 2) sudah terlihat
    await expect(page.locator('h3:has-text("Step 2: Konfigurasi")')).toBeVisible({ timeout: 15000 });


    // --- STEP 2: KONFIGURASI ---
    // Ubah FPS menjadi 60
    await page.fill('input[type="text"]', '60'); // Input number untuk FPS
    
    // Buka dropdown Gaya Kursor dan pilih Drag & Drop
    const formPanel = page.locator('.config-panel');
    await formPanel.locator('text=Hybrid — Otomatis').click();
    await page.click('text=Drag & Drop');

    // Klik tombol Mulai Render
    await page.click('button:has-text("Mulai Render")');


    // --- STEP 3: MONITORING ---
    await expect(page.locator('h3:has-text("Step 3: Monitor Proses")')).toBeVisible();
    
    // Verifikasi tag Status menunjukkan Selesai dalam waktu tertentu (membutuhkan API Testing mode)
    // Teks yang akan dicari "Selesai" atau progress bar 100%
    const jobFinishedLocator = page.locator('.n-tag:has-text("Selesai")').first();
    await expect(jobFinishedLocator).toBeVisible({ timeout: 60000 });


    // --- STEP 4: RESULT / DOWNLOAD ---
    // User bisa menekan tombol Step 4 manual, atau jika otomatis pastikan Result Panel muncul
    await page.click('div.n-step:has-text("Hasil Akhir")');
    await expect(page.locator('.result-panel')).toBeVisible();

    // Verifikasi video preview muncul
    await expect(page.locator('video')).toBeVisible();
    
    // Verifikasi tombol Download ada (didalam video preview header atau Result Panel p-4 header)
    const downloadBtn = page.locator('button:has-text("Download")').first();
    await expect(downloadBtn).toBeVisible();

    // Verifikasi format atribut href nya benar (intersepsi download jika perlu)
    // const [download] = await Promise.all([
    //   page.waitForEvent('download'),
    //   downloadBtn.click()
    // ]);
    // expect(download.suggestedFilename()).toContain('.mp4');
  });
});
