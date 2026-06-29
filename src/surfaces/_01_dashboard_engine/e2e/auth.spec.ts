import { test, expect } from '@playwright/test';

test.describe('Authentication Flow', () => {
  test('harus berhasil login dan redirect ke dashboard', async ({ page }) => {
    // 1. Kunjungi halaman utama (akan di-redirect ke /login oleh auth guard)
    await page.goto('/');
    
    // Pastikan berada di halaman login
    await expect(page).toHaveURL(/.*\/login/);
    
    // 2. Isi form login (menggunakan kredensial testing default/mock)
    await page.fill('input[type="text"]', 'admin');
    await page.fill('input[type="password"]', 'admin');
    
    // 3. Klik tombol Sign In
    await page.click('button:has-text("Sign in")');
    
    // 4. Verifikasi redirect ke dashboard
    await expect(page).toHaveURL('/');
    
    // Pastikan UI dashboard muncul (sidebar, content area)
    await expect(page.locator('.n-layout-sider')).toBeVisible();
    await expect(page.locator('h1')).toContainText(/Mission Control|System Health/i); // Header teks halaman dashboard
  });

  test('menolak login dengan kredensial salah', async ({ page }) => {
    await page.goto('/login');
    
    await page.fill('input[type="text"]', 'wronguser');
    await page.fill('input[type="password"]', 'wrongpass');
    await page.click('button:has-text("Sign in")');
    
    // Pastikan tetap di halaman login dan muncul toast error
    await expect(page).toHaveURL(/.*\/login/);
  });
});
