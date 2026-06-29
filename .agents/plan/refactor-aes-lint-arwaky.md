# Plan: Refactor PSD Timelapse to AES Architecture + lint-arwaky Compliance

Tujuan:
  Menyelaraskan repo `Psd Timelapse` dengan arsitektur AES
  dan menerapkan aturan `lint-arwaky` dengan perubahan terukur dan aman.

Masalah:
  - Saat ini ada inkonsistensi naming/layer/path walau struktur repo sudah mendekati AES.
  - Baseline lint menunjukkan 1843 pelanggaran, jadi perubahan masal berisiko besar.
  - Perubahan harus tetap menjaga `pytest` tetap hijau.

Solusi:
  Gunakan pendekatan bertahap berbasis audit, bukan rewrite besar.

---

## Tahap 1: Audit Baseline

Tujuan:
  Mengamati kondisi nyata sebelum perubahan apa pun.

Aksi:
  - Jalankan `lint-arwaky-cli check` pada repo ini dan simpan laporannya.
  - Kategorikan temuan menjadi: naming, import, quality, role, orphan.
  - Gunakan hasil itu untuk memilih batch perubahan yang berdampak besar tapi aman.

Dokumentasi:
  - Baseline lint: `/home/raka/Project/Psd Timelapse/.agent/docs/evidence/lint-baseline.md`

Catatan:
  Baseline saat ini: 1843 violations.

---

## Tahap 2: Pilih Subset Perubahan Awal

Tujuan:
  Hindari perubahan massal yang bisa memutus sistem.

Prioritas awal:
  1. Perbaiki pola naming file yang jelas melanggar konvensi lint-arwaky.
  2. Rapikan import yang melanggar aturan dependency AES.
  3. Bersihkan bypass pattern yang aman untuk diubah, contoh:
       - `# noqa`
       - `# type: ignore`
       - `# pragma: no cover`
     yang memang tidak perlu ada.

Batas:
  - Jangan rename folder massal sebelum verifikasi import.
  - Jangan ubah frontend/dashboard kecuali diminta.
  - Jangan hapus file kecuali sudah terverifikasi orphan dan tidak dipakai.

---

## Tahap 3: Eksekusi Bertahap + Verifikasi

Aturan kerja:
  - Satu batch = satu topik perubahan kecil.
  - Setiap batch diikuti:
      `pytest`
      `lint-arwaky-cli check <scope>`
  - Jika ada regresi, revert batch itu dan cari pendekatan lain.

Batch contoh:
  - Batch A: rapikan TMS header + bersihkan bypass comment yang aman
  - Batch B: perbaiki naming file capability/contract/infra yang tinggi dampak
  - Batch C: perbaiki import lintas layer yang melanggar AES201
  - Batch D: audit orphan + pindakan penyelamatan atau penghapusan

---

## Tahap 4: Governance

Tujuan:
  Membuat repo bisa diperiksa berulang kali.

Aksi:
  - Dokumentasikan setiap mutasi dalam log plan.
  - Tambahkan workflow atau perintah yang menjalankan:
      - `pytest`
      - `lint-arwaky-cli check`
    dengan threshold.
  - Tetapkan kebijakan: tidak ada bypass baru tanpa penjelasan eksplisit.

---

## Artefak Plan

| File | Tahap |
|------|-------|
| `.agent/docs/evidence/lint-baseline.md` | 1 |
| `.agent/docs/plan/refactor-batches.md` | 2-3 |
| `.agent/docs/report/refactor-validation.md` | 3 |
| `.agent/docs/evidence/tooling-config.md` | 4 |

---

## Batasan

- Hanya ubah yang melanggar arsitektur atau lint-arwaky.
- Pertahankan perilaku runtime PSD Timelapse.
- Jika ditemukan risiko regresi besar, hentikan dan laporkan sebelum lanjut.

---

*Plan untuk repo: `/home/raka/Project/Psd Timelapse`*
*Lint tool ref: `/home/raka/mcp-arwaky/lint-arwaky`*
