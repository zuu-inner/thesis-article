# Laporan Migrasi Naskah ke Template JITK

Tanggal: 23 Desember 2026

Sumber naskah: `drafts/article-draft.md`. Template pristine:
`Template_Jurnal_JITK_Nusa_Mandiri_V12.docx` (SHA-256
`c3fdcfae22fc9f4ed38eabfbbddc7b1bde961a0a647a224f1d7ef9ac863ff199`, tidak
diubah). Arsip AVITEC `article.docx` dan `drafts/article-draft-template.docx`
tidak disentuh.

## 1. Pipeline dan output

```powershell
python scripts/Builder/build_docx_jitk.py
pwsh -File scripts/Builder/export_pdf.ps1 `
  -Docx article/drafts/article-jitk.docx `
  -Pdf article/drafts/article-jitk.pdf
python scripts/FinalAudit/verify_jitk_manuscript.py
```

Output:

- `drafts/article-jitk.docx` — naskah JITK dua kolom dari template resmi.
- `drafts/article-jitk.pdf` — hasil ekspor Word COM.
- `drafts/final-audit/validation-jitk.json` — laporan verifikasi.

Builder JITK menyalin template lalu mengisi: judul 14 pt bold, penulis dan
afiliasi, lisensi CC BY-NC 4.0 dan banner jurnal (dari template), abstrak
250 kata, 5 kata kunci, heading wajib, 6 gambar dan 8 tabel dengan caption
`Figure N.`/`Table N.` serta 14 baris `Source: (Research Results, 2026)`,
persamaan OMML Cambria Math 14 pt, bagian penutup, dan 42 referensi IEEE.
Gambar dan tabel lebar ditempatkan pada section satu kolom sementara prose
berada pada section dua kolom (mengikuti `w:cols` template: 4391+4391 twip).

Catatan teknis: template JITK asli memiliki `w14:paraId` duplikat di
`footer1.xml`/`footer2.xml`. Builder memperbaiki duplikasi itu pada salinan
output tanpa mengubah file template.

## 2. Hasil verifikasi

Lulus:

- template pristine utuh; judul 11 kata (<= 14); abstrak 250 kata;
  kata kunci 5 (>= 5);
- urutan bagian wajib: INTRODUCTION, MATERIALS AND METHODS, RESULTS AND
  DISCUSSION, CONCLUSION, DECLARATION OF AI USE, AUTHOR CONTRIBUTIONS,
  FUNDING, CONFLICT OF INTEREST STATEMENT, REFERENCE;
- Figure 1–6, Table 1–8, 14 baris Source, 14 objek OMML, body dua kolom;
- resolusi efektif gambar naskah: 1066–1280 dpi (>= 300 dpi; logo CC dari
  template tidak dihitung);
- seluruh referensi, gambar, tabel, dan deklarasi AI ada di PDF.

Belum memenuhi pedoman JITK:

1. **Panjang**: PDF saat ini **19 halaman** (ekstraksi teks ~9.684 kata,
   body prose 6.530 kata + abstrak 250 + supplementary 232 + 42 referensi).
   JITK meminta 6–8 halaman A4 termasuk gambar, tabel, dan pustaka.
2. **Kebaruan referensi**: hanya **25 dari 42 (59,5%)** referensi terbit
   2022–2026; dengan batas 2021 menjadi 28/42 (66,7%). Pedoman JITK meminta
   minimal 80% sumber primer terbit dalam 5 tahun terakhir.

## 3. Audit referensi untuk aturan JITK

Distribusi tahun 42 referensi:

| Tahun | Jumlah |
|---|---:|
| 2026 | 5 |
| 2025 | 9 |
| 2024 | 3 |
| 2023 | 5 |
| 2022 | 3 |
| 2021 | 3 |
| 2020 | 4 |
| 2019 | 5 |
| 2018 | 1 |
| 2017 | 3 |
| 2015 | 1 |

Referensi sebelum 2022 (17 entri):

- [1] 2017 — RFC 8259 (standar; bukan artikel riset primer)
- [3] 2019 — simdjson
- [4] 2017 — Mison
- [5] 2018 — Sparser
- [7] 2019 — parallel semi-structured processing
- [8] 2020 — structural index construction
- [9] 2017 — FAD.js
- [10] 2021 — JSON Tiles
- [14] 2019 — JSON data model and query languages
- [17] 2020 — SJSON
- [18] 2019 — CORES
- [21] 2021 — number parsing
- [22] 2021 — UTF-8 validation
- [27] 2020 — Base64 SIMD
- [38] 2015 — scientific benchmarking methodology (lebih tua dari 10 tahun)
- [39] 2019 — software microbenchmarking
- [40] 2020 — computer comparisons

Pilihan penanganan (perlu keputusan pembimbing/penulis):

- **Opsi A — ganti 9 referensi lama**: ganti 9 referensi pra-2022 dengan
  artikel primer 2022+ yang mendukung klaim yang sama (target 34/42 = 81%).
  Kandidat baru perlu dicari dari `out/rag/`/`assets/bib/cites.bib`; entri
  uncited yang tersedia saat ini kebanyakan topik WebAssembly, sehingga klaim
  JSON klasik tetap butuh referensi pengganti yang relevan.
- **Opsi B — ringkas daftar pustaka**: hilangkan 11 referensi pra-2022 yang
  sitasinya dapat digabung/dihapus, sehingga 25/31 = 80,6% (klaim tetap
  dipertahankan tanpa referensi lama yang terhapus).
- **Opsi C — pertahankan** dan beri justifikasi referensi fondasional;
  risiko ditolak editor karena aturan 80% tidak terpenuhi.

## 4. Opsi pemadatan panjang naskah

Kenaikan halaman berasal dari prose dua kolom (~11 halaman), blok
gambar/tabel full-width (~4–5 halaman), dan daftar pustaka (~3 halaman).
Untuk mencapai 6–8 halaman diperlukan pemadatan editorial yang menyentuh isi
dan tampilan, sehingga tidak dilakukan tanpa persetujuan:

- **Opsi 1 — padat penuh ke 6–8 halaman**: potong prose menjadi ~3.500–4.500
  kata, gabungkan Tabel 3–5 (A–C) menjadi satu tabel, gabungkan Tabel 6–7,
  jauhkan Figure 2/3 (protokol/alur inferensi) ke supplementary atau ganti
  satu diagram ringkas, kurangi referensi ke ~25–30 entri.
- **Opsi 2 — versi JITK ringkas terpisah**: pertahankan naskah AVITEC penuh
  sebagai arsip dan buat varian JITK yang dipadatkan sesuai Opsi 1.
- **Opsi 3 — kirim versi 19 halaman**: konten lengkap dan konsisten dengan
  hasil, tetapi melanggar pedoman panjang 6–8 halaman.

## 5. Batasan dan keputusan tertunda

- Referensi jurnal di `article-jitk.docx` masih memakai gaya IEEE seperti
  naskah AVITEC; entri yang sama tetapi tahun lama tetap gagal aturan
  kebaruan JITK.
- Penulis tunggal belum mengisi nomor/kategori kontribusi CRediT; teks
  kontribusi dari naskah dipertahankan apa adanya.
- Baris riwayat artikel masih berisi `[pending]` untuk Submitted/Revised/
  Accepted/Published.
- Meta data lolos verifikasi; tidak ada gambar tabel hasil crop; semua tabel
  berupa tabel Word asli.
