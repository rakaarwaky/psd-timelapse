import { test, expect } from '@playwright/test';
import path from 'path';

test.describe('E2E Render Workflow', () => {
  test('should complete the full Render pipeline (Upload -> Config -> Process -> Monitor -> Download)', async ({ page }) => {
    // Navigate to local dashboard
    await page.goto('/');

    // 1. Check title
    await expect(page).toHaveTitle(/DevCenter Dashboard/);

    // Navigate to Rendering page
    await page.getByRole('link', { name: 'Rendering' }).click();
    await expect(page.getByText('⚙️ Konfigurasi Render')).toBeVisible({ timeout: 10000 }); // Form visible initially or Upload panel

    // Check we are on Step 1: Upload PSD file
    await expect(page.locator('.n-step').nth(0)).toHaveClass(/n-step--process/);

    // Simulate PSD Upload (using our test PSD file path)
    const testFilePath = path.join(__dirname, '../../../../tests/test.psd');

    // Wait for the dropzone/file input to be ready
    const fileChooserPromise = page.waitForEvent('filechooser');
    await page.locator('.drop-zone').click();
    const fileChooser = await fileChooserPromise;
    await fileChooser.setFiles(testFilePath);

    // Verify it accepted the file
    await expect(page.locator('.drop-zone-loaded')).toBeVisible();

    // Click next to Configuration (Step 2)
    await page.getByRole('button', { name: /Lanjut ke Konfigurasi/i }).click();

    // Current step should be 2 now
    await expect(page.locator('.n-step').nth(1)).toHaveClass(/n-step--process/);

    // Click start render
    await page.getByRole('button', { name: /Mulai Proses Render/i }).click();

    // The system should shift to Step 3 (Monitoring) AND then transition to Step 4 when complete.
    // Instead of polling WebSocket, we examine the UI status changes.
    // Step 3 UI
    await expect(page.locator('.n-step').nth(2)).toHaveClass(/n-step--process/, { timeout: 5000 });

    // It might take ~15-30s depending on test PSD complexity to render.
    // It will eventually show Step 4
    await expect(page.locator('.n-step').nth(3)).toHaveClass(/n-step--process/, { timeout: 60000 });

    // Step 4 UI
    await expect(page.getByText('🎬 Hasil Render')).toBeVisible();

    // Make sure a video is generated
    const videoPreview = page.locator('video');
    await expect(videoPreview).toBeVisible({ timeout: 10000 });

    // Check that the download button exists and is not disabled
    const downloadButton = page.getByRole('button', { name: /Download Asli/i });
    await expect(downloadButton).toBeVisible();
    await expect(downloadButton).not.toBeDisabled();
    
    // Optionally check if download URL works (intercept download event)
    const downloadPromise = page.waitForEvent('download');
    await downloadButton.click();
    const download = await downloadPromise;
    
    // Validate file downloaded
    expect(download.suggestedFilename()).toMatch(/\.mp4$/);
  });
});
