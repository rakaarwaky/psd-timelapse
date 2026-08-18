# PSD Timelapse Engine — PRD Revisi v2.1

**Status:** Scope locked — P0 integration hardening

**Product:** Local PSD-to-MP4 cinematic timelapse controller

**Input:** Satu file `.psd` per proses

**Output:** Satu file `.mp4` per proses

**Execution model:** Sequential, satu proses aktif pada satu waktu

**Documentation baseline:** PRD = product scope, FRD = module behavior, README = developer operation. No feature implementation should begin until the related documentation and acceptance contract are current.

## 1. Keputusan produk

PSD Timelapse Engine bukan SaaS multi-tenant dan bukan platform batch processing. Produk ini adalah aplikasi lokal yang menerima satu PSD, menjalankan pipeline secara berurutan, dan menghasilkan satu video MP4 sinematik. Pengguna mengendalikan proses melalui satu web dashboard lokal. Integrasi agentic eksternal yang dipertahankan hanya Model Context Protocol (MCP).

> **Prinsip utama:** satu input, satu pipeline aktif, satu output, satu controller.

Aplikasi tidak perlu memiliki akun pengguna, JWT, rate limiting, billing, cloud deployment, multi-tenant storage, distributed lock, scheduler, atau parallel worker. Semua state proses berada pada satu application controller dan seluruh tahapan dieksekusi secara deterministik dari awal sampai akhir.

## 2. Tujuan dan non-goals

### 2.1 Tujuan utama

Tujuan produk adalah menghasilkan video proses desain yang akurat dan sinematik dari struktur layer PSD tanpa screen recording manual. Kualitas visual inti berasal dari urutan layer yang benar, motion path, camera direction, brush simulation, drag animation, blending, cursor, dan encoding MP4 yang konsisten.

### 2.2 Non-goals

| Tidak dikerjakan | Alasan |
|---|---|
| Batch processing | Produk hanya memproses satu video pada satu waktu. |
| Parallel/concurrent jobs | Tidak diperlukan untuk scope sequential dan menyulitkan determinisme. |
| SaaS publik atau multi-tenant | Dashboard hanya controller lokal untuk aplikasi. |
| Public REST API | Endpoint internal dashboard bukan produk API publik. |
| JWT, user account, rate limiting | Tidak ada model pengguna remote pada scope ini. |
| WebSocket platform terpisah | Progress cukup disajikan oleh dashboard melalui controller lokal. |
| Cloud deployment dan MinIO | Penyimpanan lokal sudah cukup untuk target produk. |
| H.265 sebagai target wajib | H.264 menjadi output wajib; codec tambahan hanya boleh menjadi extension. |
| AI narrative planning dan custom theme platform | Bukan core value pada fase produk ini. |
| Scheduler dan distributed lock | Tidak ada job paralel atau worker terdistribusi. |

## 3. Target pengguna

| Persona | Kebutuhan utama |
|---|---|
| Digital artist | Mengubah PSD menjadi video proses untuk portofolio atau media sosial. |
| Freelance designer | Mendapatkan output sinematik tanpa merekam layar secara manual. |
| Design educator | Menampilkan urutan pembangunan desain secara akurat. |

Studio manager dengan kebutuhan batch, API integration, dan queue orchestration berada di luar scope versi ini.

## 4. Pipeline produk P0

```text
PSD
  ↓
Scripting: parse, validate, classify, sequence, duration, manifest
  ↓
Animator: motion path, brush reveal, drag motion, camera keyframes
  ↓
Compositor: coordinate mapping, layer blending, z-order, cursor/UI overlay
  ↓
Rendering: frame encoding, progress, H.264 MP4
  ↓
Local Dashboard: status, logs, preview metadata, download output
```

Pipeline harus berjalan dalam satu application controller dengan state eksplisit:

```text
IDLE
  → VALIDATING
  → PLANNING
  → ANIMATING
  → COMPOSITING
  → ENCODING
  → COMPLETED
```

Pada error atau pembatalan, controller berpindah ke `FAILED` atau `CANCELLED`. Hanya satu state proses yang boleh aktif. Input baru harus ditolak ketika controller berada pada state selain `IDLE`, `COMPLETED`, `FAILED`, atau `CANCELLED`.

## 5. Scope P0 — semua fitur inti wajib

### P0.1 Scripting dan PSD analysis

Scripting wajib membaca struktur layer PSD melalui contract reader, memvalidasi PSD, menghitung complexity berdasarkan area ratio, mengklasifikasikan layer, menyusun urutan action, dan menghasilkan manifest yang menjadi single source of truth untuk animator.

Acceptance criteria-nya adalah fixture empat atau lima layer menghasilkan jumlah action yang sama dengan layer yang dianimasikan; layer background dapat ditandai sebagai non-animated; classification mendukung BRUSH, DRAG, dan NONE; duration dihitung dari satu capability resmi; serta manifest dapat dibaca tanpa kehilangan nama, z-order, bounds, visibility, dan timing.

### P0.2 Animator dan cinematic motion

Animator wajib mendukung cubic Bezier motion path, easing linear/ease-in/ease-out, drag animation, brush reveal mask, pressure simulation, dan camera pan/zoom. Camera state minimal memiliki dua keyframe dan harus di-clamp ke canvas bounds. Produk hanya memiliki dua mode layer animation: `drag` memindahkan layer dengan opacity penuh, sedangkan `brush` membuka area artwork melalui reveal mask progressive; opacity fade-in seluruh layer bukan perilaku yang valid.

Acceptance criteria-nya adalah setiap action menghasilkan animation state yang dapat direproduksi; invalid path memiliki fallback linear; brush animation menghasilkan reveal mask valid; drag motion tidak menghasilkan lompatan posisi; dan camera bergerak sesuai keyframe tanpa keluar dari batas canvas.

### P0.3 Compositor dan visual correctness

Compositor wajib menggabungkan frame berdasarkan coordinate mapping world/canvas/camera/viewport, opacity, visibility, z-order, dan blend mode. Minimal mode yang wajib tervalidasi adalah Normal, Multiply, Screen, dan Overlay; dukungan mode tambahan dapat ditambahkan setelah correctness dasar stabil. Cursor brush/drag dan UI overlay termasuk bagian core karena video harus memperlihatkan proses, bukan hanya hasil akhir.

Acceptance criteria-nya adalah lima layer menghasilkan frame buffer dengan z-order dan pixel output yang benar; layer tersembunyi tidak ikut dirender; opacity diterapkan konsisten; invalid blend fallback ke Normal; cursor berada pada posisi animation state; dan frame assembly tidak mengubah ukuran output.

### P0.4 Rendering MP4

Rendering wajib menghasilkan H.264 MP4 dengan default 1080×1920, 30 FPS, CRF 18, dan pixel format yuv420p. Encoding harus menerima frame buffer compositor, mengeluarkan progress ke controller, dan membersihkan temporary resources ketika selesai, gagal, atau dibatalkan.

Acceptance criteria-nya adalah PSD fixture nyata dapat menghasilkan MP4 valid yang lolos ffprobe; jumlah frame, frame rate, resolusi, codec, dan pixel format sesuai konfigurasi; progress meningkat monoton; dan error FFmpeg diteruskan sebagai error yang dapat ditampilkan dashboard.

### P0.5 Sequential application controller

System layer hanya menyediakan config, structured logging, local output paths, cancellation, progress aggregation, dan satu sequential process controller. Queue in-memory boleh digunakan sebagai detail internal sederhana, tetapi tidak boleh berkembang menjadi batch queue, scheduler, distributed lock, atau parallel worker.

Acceptance criteria-nya adalah hanya satu proses dapat berjalan; proses kedua ditolak dengan status yang jelas; cancel menghentikan tahapan aktif dan membersihkan temporary output; failure menyimpan error ID serta log context; rerun setelah selesai atau gagal dapat dilakukan; dan seluruh state transition dapat diuji tanpa Redis atau service eksternal.

### P0.6 Local web dashboard controller

Web dashboard adalah satu-satunya UI utama. Dashboard harus dapat memilih atau mengunggah satu PSD lokal, memilih konfigurasi output dasar, memulai proses, menampilkan state dan progress per tahap, menampilkan log/error, membatalkan proses, serta menyediakan link ke MP4 ketika selesai.

Dashboard tidak dirancang sebagai SaaS. Backend dashboard boleh menggunakan HTTP endpoint internal, polling, atau mekanisme lokal sederhana untuk komunikasi browser-controller, tetapi endpoint tersebut bukan public API contract dan tidak membutuhkan JWT, user account, rate limiting, tenant isolation, atau cloud storage.

Acceptance criteria-nya adalah pengguna dapat menjalankan satu render dari dashboard sampai MP4 tersedia; tombol start disabled ketika proses aktif; cancel memperbarui state; error tampil dengan pesan yang dapat ditindaklanjuti; dan output dapat diunduh dari mesin lokal.

## 6. Scope P1 — integrasi MCP dan penyempurnaan non-core

P1 hanya dikerjakan setelah seluruh P0 lulus acceptance test end-to-end. Dokumentasi P0 wajib menjelaskan input, output, state transition, error handling, dan acceptance evidence sebelum implementasi P1 dimulai.
Fitur P1 utama adalah MCP server atau MCP adapter untuk memanggil operasi yang sudah tersedia pada application controller: inspect PSD, validate PSD, start sequential render, read progress, cancel render, dan retrieve output metadata.

MCP tidak boleh menambahkan business logic baru atau bypass dashboard/controller. MCP hanya menjadi interface tambahan ke contract yang sama. Jika waktu tersedia, CLI dapat dipertahankan sebagai developer utility untuk diagnosis lokal, tetapi CLI bukan acceptance gate produk dan tidak boleh menggeser penyelesaian P0.

## 7. Feature matrix revisi

| Feature | Prioritas | Status target |
|---|:---:|---|
| PSD layer analysis | P0 | Wajib |
| Layer classification dan sequencing | P0 | Wajib |
| Timeline dan duration single-source | P0 | Wajib |
| Cubic Bezier dan easing | P0 | Wajib |
| Brush stroke/reveal simulation | P0 | Wajib |
| Drag animation | P0 | Wajib |
| Camera pan/zoom | P0 | Wajib |
| Coordinate mapping | P0 | Wajib |
| Layer blending dan z-order | P0 | Wajib |
| Cursor dan UI overlay | P0 | Wajib |
| H.264 MP4 encoding | P0 | Wajib |
| Progress dan cancellation | P0 | Wajib |
| Sequential one-video controller | P0 | Wajib |
| Local web dashboard controller | P0 | Wajib |
| Batch processing | Removed | Tidak dikerjakan |
| Parallel worker/scheduler/distributed lock | Removed | Tidak dikerjakan |
| Public REST API/SaaS | Removed | Tidak dikerjakan |
| JWT/rate limiting/multi-tenant storage | Removed | Tidak dikerjakan |
| CLI as primary surface | Deferred | Optional developer utility |
| MCP integration | P1 | Dikerjakan setelah P0 |
| AI narrative planning | Removed | Tidak dikerjakan |
| Custom themes platform | Removed | Tidak dikerjakan |
| Cloud deployment | Removed | Tidak dikerjakan |

## 8. Urutan implementasi yang baru

| Urutan | Paket pekerjaan | Output wajib |
|---:|---|---|
| 1 | Baseline branch dan kontrak pipeline | Branch dari `origin/develop`, quality gates hijau, contract input/output setiap tahap terdokumentasi. |
| 2 | Pipeline integration hardening | Test resmi `PSD → scripting → animator → compositor → rendering → MP4`. |
| 3 | Animator acceptance tests dan penyempurnaan | Test Bezier, easing, brush, drag, camera, bounds, dan fallback. |
| 4 | Compositor correctness dan golden-frame tests | Test coordinate mapping, z-order, blend, cursor, overlay, dan frame buffer. |
| 5 | Sequential application controller | State machine, cancel, failure, retry manual, one-active-process invariant. |
| 6 | Local dashboard controller | Start, progress, logs, cancel, output metadata, dan download lokal. |
| 7 | End-to-end P0 hardening | Regression fixture, performance baseline, cleanup, packaging, dan CI gate. |
| 8 | MCP adapter | Tool/resource MCP untuk inspect, render, progress, cancel, dan output metadata. |

## 9. Definition of Done P0

P0 dinyatakan selesai apabila satu pengguna dapat menjalankan satu PSD melalui local dashboard, pipeline memproses semua tahapan secara sequential, output MP4 memenuhi spesifikasi, progress dan cancellation bekerja, error dapat dijelaskan melalui log, proses kedua ditolak ketika proses pertama aktif, dan seluruh test/lint/type/security/build gates lulus.

Tidak ada acceptance criterion P0 yang mensyaratkan batch processing, parallel execution, public API, JWT, SaaS deployment, cloud storage, atau dashboard multi-user.

## Referensi

[1]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/PRD.md "PRD PSD Timelapse sebelumnya"
[2]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/ARCHITECTURE.md "Arsitektur AES PSD Timelapse"
[3]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/scripting/FRD.md "FRD Scripting"
[4]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/animator/FRD.md "FRD Animator"
[5]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/compositor/FRD.md "FRD Compositor"
[6]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/system/FRD.md "FRD System"
[7]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/api/FRD.md "FRD API yang dipangkas dari scope produk"
