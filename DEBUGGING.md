# PSD Timelapse — Debugging & Diagnostics Guide

Dokumen ini menjelaskan alur kerja, perintah CLI, dan metodologi diagnostik untuk memecahkan masalah rendering, geometri layer, area aman (*safe zones*), dan pergerakan kursor pada pipeline PSD-to-MP4.

---

## 🛠️ Ringkasan Perintah Debug CLI

Semua fitur diagnostik dapat dijalankan langsung melalui CLI `psd-timelapse` atau alias cepat `psd`:

| Perintah | Opsi Tambahan | Fungsi Utama |
|---|---|---|
| `psd-timelapse compositor inspect <file.psd>` | `--json` | Menghitung metrik geometri 2.5D, rasio skala fit, viewport rect, dan posisi 3D tiap layer. |
| `psd-timelapse debug inspect <file.psd>` | `--json` | Format JSON / ringkasan terformat dari diagnostik geometri scene space. |
| `psd-timelapse debug mockup <file.psd>` | `--frame <idx>`, `--output-dir <dir>`, `--contact-sheet` | Merender visual debug frame dengan safe-area grid Photoshop, outline panel, dan strip contact sheet. |
| `psd-timelapse debug ui <file.psd>` | `--frame <idx>`, `--output <path>` | Merender satu frame transparan dari Photoshop UI shell (layers panel, toolbars, active layer highlight). |
| `psd-timelapse debug cursor <file.psd>` | `--frame <idx>`, `--output-dir <dir>` | Merender animasi kursor mouse dan *brush ring* di atas background checkerboard transparan. |

---

## 🔍 Alur Kerja Diagnosis Masalah (Debugging Workflows)

### 1. Menyelidiki Layer Terpotong atau Posisi Salah (*Geometry & Clipping*)

**Gejala Masalah:**
- Gambar artwork bergeser dari posisi baju/hoodie.
- Desain terpotong (*clipped*) secara tidak wajar di pinggir kanvas dokumen.
- Skala kanvas terlalu kecil atau terlalu besar.

**Langkah Diagnosis:**
```bash
psd-timelapse compositor inspect fixtures/sycan-front-shirt.psd
```

**Output Contoh:**
```text
=== PSD Scene Geometry Diagnostics: sycan-front-shirt.psd ===
  Scene Size        : 1254 x 1298 px
  Scene Origin      : (145, 80)
  Document Viewport : (107, 258, 973, 1358)
  Scene Fit Scale   : 0.7377
  UI Scale          : 1.16111
  World Clip Bounds : [-502.761, -462.122, 502.761, 815.1]
  Extracted Layers  : 4
    - mockup only hoodie   bounds=(145, 80, 1399, 1378) alpha=(0, 0, 1254, 1298) world=(0.0, 0.0, 0.0)
    - design left          bounds=(160, 756, 290, 1040) alpha=(0, 0, 130, 284)  world=(-403.524, -124.672, 0.0)
    - design right         bounds=(1244, 764, 1389, 1039) alpha=(0, 0, 145, 275) world=(401.68, -127.254, 0.0)
    - design center        bounds=(406, 482, 1152, 1156) alpha=(0, 0, 746, 674) world=(5.164, -66.393, 0.0)
```

**Poin Pemeriksaan:**
1. **`world` coordinate**: Layer latar / template utama (`mockup only hoodie`) harus selalu memiliki posisi world di `(0.0, 0.0, 0.0)` sebagai acuan centering.
2. **`World Clip Bounds`**: Nilai `[-left, -top, right, bottom]` membatasi jendela proyeksi orthographic di viewport dokumen.
3. **`alpha_bbox`**: Jika `alpha_bbox` bernilai `None`, layer tersebut kosong atau sepenuhnya transparan.

---

### 2. Memeriksa Area Aman & Tumpang Tindih UI (*Safe-Area Auditing*)

**Gejala Masalah:**
- Gambar artwork terpotong oleh panel tool Photoshop atau tertutup oleh header navigasi atas.

**Langkah Diagnosis:**
```bash
# Render frame ke-50 ke folder debug
psd-timelapse debug mockup fixtures/sycan-front-shirt.psd --frame 50 --output-dir /tmp/debug-mockup
```

**Arti Warna Garis Overlay pada Gambar (`frame-0050.png`):**

| Warna & Garis | Label Wilayah | Fungsi / Batasan |
|---|---|---|
| 🟩 **Garis Putus Hijau** | `DESIGN SAFE AREA` | **Area Aman Desain Utama.** Seluruh artwork kaos dan detail penting harus berada di dalam kotak ini. |
| 🟨 **Garis Kuning Tebal** | `DOCUMENT VIEWPORT` | Batas viewport dokumen kanvas Photoshop yang aktif. |
| 🟥 **Garis Merah Atas** | `HEADER SAFE AREA` | Area judul, menu bar, dan tab Photoshop. Objek tidak boleh menabrak area ini. |
| 🟦 **Garis Biru Sisi Kiri** | `LEFT TOOLBAR` | Toolbar Photoshop (kuas, selection, move tool). |
| 🟪 **Garis Ungu Sisi Kanan** | `RIGHT SIDEBAR` / `LAYERS PANEL` | Panel layer, warna, dan riwayat di sebelah kanan. |
| 🔴 **Garis Silang Merah** | *Center Crosshair* | Titik tengah matematis dari dokumen viewport. |

---

### 3. Memeriksa Progresi Transisi Animasi Cepat (*Contact Sheet*)

**Gejala Masalah:**
- Ingin melihat urutan munculnya layer tanpa harus menunggu encoding video MP4 selesai dan memutarnya berulang-ulang.

**Langkah Diagnosis:**
```bash
psd-timelapse debug mockup fixtures/sycan-front-shirt.psd --output-dir /tmp/debug-mockup --contact-sheet
```

**Hasil:**
- File `/tmp/debug-mockup/contact-sheet.png` dihasilkan.
- Menampilkan strip thumbnail horizontal 5 frame kunci (`frame 0`, `frame 71`, `frame 142`, `frame 213`, `frame 284`).
- Memudahkan review visual cepat terhadap efek *brush reveal* atau *drag-and-drop*.

---

### 4. Menyelidiki Posisi & Radius Kuas Kursor (*Cursor Motion*)

**Gejala Masalah:**
- Kursor mouse menggambar di luar area layer atau ukuran lingkaran kuas (*brush ring*) terlalu besar/kecil.

**Langkah Diagnosis:**
```bash
psd-timelapse debug cursor fixtures/sycan-front-shirt.psd --frame 50 --output-dir /tmp/debug-cursor
```

**Hasil:**
- Menghasilkan `/tmp/debug-cursor/cursor-frame-0050.png`.
- Menampilkan layer kursor pointer dan brush circle di atas latar checkerboard netral untuk memeriksa presisi koordinat `(X, Y)` dan ukuran radius kuas pada frame tersebut.

---

### 5. Memeriksa Antarmuka Shell UI Photoshop (*UI Shell*)

**Gejala Masalah:**
- Ikon mata (*visibility icon*) layer di panel kanan tidak menyala sesuai jadwal, atau nama layer aktif tidak ter-highlight warna biru.

**Langkah Diagnosis:**
```bash
psd-timelapse debug ui fixtures/sycan-front-shirt.psd --frame 50 --output /tmp/test-ui.png
```

**Hasil:**
- Menghasilkan gambar PNG murni dari shell antarmuka Photoshop untuk frame tersebut.
- Memeriksa rendering daftar layer di panel kanan pada frame ke-50.

---

## 🏛️ Arsitektur & Letak Modul

Semua fungsi debug mengikuti arsitektur **AES (Agentic Engineering System)**:

```
modules/
├── cli/
│   ├── src/
│   │   └── surface_cli_debug_command.py     # Smart Surface: DebugCommand
│   └── tests/
│       └── test_cli_debug_command.py         # Automated acceptance & unit tests
├── compositor/
│   └── src/
│       └── utility_debug_renderer.py        # Stateless Utility: Grid, checkerboard, math
└── root_cli_main_entry.py                   # Canonical CLI entrypoint (psd & psd-timelapse)
```
