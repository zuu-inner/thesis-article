# Revisi Bimbingan - 4 Desember 2026

Naskah: **"On-Demand JSON Parsing in Node.js Servers via WebAssembly: A Multi-Boundary Evaluation"**
Sumber keluhan: `data/bimbingan-tugas-akhir-transcribed.jsonl` (transkrip bimbingan).
Branch: `fix/article-supervision-revision` (basis `cb22c9c`). Revisi naskah masuk
commit `e23fb88`; pass ukuran figur dan layout ini di-commit terpisah.

Catatan ini menggambarkan status **terkini**. Laporan audit bertanggal
(`final-report-2026-11-25.md`, `final-quality-review.md`, `manuscript-change-log.md`)
tetap disimpan sebagai snapshot historis; angka pagination, caption, dan layout
figur di dalamnya tidak lagi menggambarkan build 2026-12-04.

## 1. Keluhan bimbingan dan tindakannya

| # | Keluhan | Tindakan | Bukti |
|---|---|---|---|
| 1 | Belum ada kalimat judgement eksplisit bahwa full materialization adalah masalah nyata; harus didukung paper, bukan asumsi penulis | Abstract diberi kalimat judgement dengan sitasi `[2, 5]`; Introduction paragraf 1 dan 3 menyatakan bahwa eager materialization adalah biaya terdokumentasi, dengan `[2]`, `[5]`, `[10]`, `[13]` | `drafts/article-draft.md` Abstract; Introduction paragraf 1-3 |
| 2 | Abstract bergaya daftar/"step-step" | Abstract ditulis ulang sebagai prosa satu paragraf, 246 kata | `validation-2026-12-04.json` -> `counts.abstract_words = 246` |
| 3 | Semua flowchart wajib punya node start dan end | Ketiga diagram Mermaid memakai `([...])` untuk START dan END; tidak ada diagram tanpa keduanya | `data/mmd/fig{1,2,3}*.mmd` |
| 4 | Caption maksimal 50 kata | 6 caption figur: 48, 38, 45, 49, 41, 42 kata; 8 caption tabel: 12-37 kata | `drafts/article-draft.md` baris `%%FIGURE` / `%%TABLE` |
| 5 | Label flowchart harus tegas dan bermakna; hapus label kabur seperti "grouping"/"Per-engine round values" | Node diberi label operasional dan keputusan eksplisit; evaluasi memakai "Compare ZE against V8 ... V8 is the baseline" | `data/mmd/fig1-boundaries.mmd`, `fig2-measurement-protocol.mmd`, `fig3-decision-flow.mmd` |
| 6 | Langkah tanpa manfaat dihapus (contoh: penyamaan timestamp) | Node timestamp dihapus dari diagram protokol | `data/mmd/fig2-measurement-protocol.mmd` |
| 7 | Tanpa em dash | 0 em dash di badan naskah; 2 tersisa hanya di judul referensi verbatim `[7]` dan `[42]` | hitungan `U+2014` pada `article-draft.md` |
| 8 | Jelaskan alasan 15 round dan CI 95% | Methods 2.3-2.4: paragraf justifikasi 15 round (dengan `[38]`, `[39]`, `[41]`), paragraf penjelasan CI 95% (percentile 2,5/97,5, B = 10.000, seed 20261117, BCa sebagai sensitivitas), dan aturan baca interval terhadap 1 | Methods 2.3-2.4 |
| 9 | Alasan memilih median perlu sitasi paper | Paragraf median di Methods dengan `[2]`, `[38]`, `[41]` | Methods 2.4 |
| 10 | Results & Discussion distrukturisasi per RQ; hasil dulu, diskusi per RQ | Heading `## RQ1/RQ2/RQ3` untuk hasil, lalu `### RQ1/RQ2/RQ3` untuk interpretasi, ditambah dua subbagian cross-boundary | `article-draft.md` bagian 3 |

## 2. Perubahan figur

| Figur | Perubahan | Ukuran kanvas (CSS px) | Tampil di DOCX | Teks efektif |
|---|---|---|---|---|
| Figure 1 | Layout tiga kolom boundary paralel (A-C, D, E) karena kelima boundary adalah alternatif, bukan urutan; label dipadatkan; START/END dan node evaluasi V8-sebagai-baseline | 722 x 629 | 6,10 x 5,31 in, 1.183 dpi | 8,5 pt |
| Figure 2 | START/END; label run/round/parity gate dipadatkan; node timestamp dihapus; spacing Mermaid dirapatkan | 526 x 830 | 4,31 x 6,80 in, 1.220 dpi | 8,3 pt |
| Figure 3 | Alur bootstrap dan tiga cabang interval eksplisit; label klaim dipadatkan; START/END | 660 x 610 | 6,10 x 5,64 in, 1.082 dpi | 9,3 pt |

Teks efektif dihitung dari font Mermaid 14 px: `14 x 72 x lebar_tampil / lebar_SVG`
(Figure 2 dibatasi tinggi 6,8 in, jadi memakai tinggi). Ketiga figur kini di atas
ambang AVITEC 8-10 pt. Chart Matplotlib (Figure 4-6) memakai font dasar 10 pt
pada kanvas 7,0-7,3 in; pada lebar tampil 6,1 in teks efektif 8,4-8,8 pt.

Figure 1 muat di halaman 4 bersama Table 1 dan paragrafnya. Figure 2 memulai
halaman 6, dan Figure 3 muat di halaman 7 bersama teks Methods. Tidak ada
halaman yang hanya berisi figur. Halaman 10-11 kini padat (Table 4-6,
Figure 5-6, dan teks), sehingga whitespace besar pada build sebelumnya hilang.
Sisa whitespace wajar: sekitar 1,2 in di bawah halaman 5 karena Figure 2 pindah
halaman, dan sekitar 2 in sebelum daftar referensi di halaman 13. Tidak ada
teks yang terpotong dan tidak ada halaman kosong.

## 3. Verifikasi

| Gate | Hasil |
|---|---|
| `scripts/Builder/verify_docx.py` | **14/14 PASS** |
| `scripts/FinalAudit/verify_final_manuscript.py` | **19/19 PASS**, 0 failed |
| Laporan validasi | `drafts/final-audit/validation-2026-12-04.json` |
| Halaman PDF | 15 |
| QA render | `drafts/qa-render/page-01..15.png` |
| Resolusi figur | 1.082-1.220 dpi (ambang 1.000) |
| DOCX | 3.592.021 B, SHA-256 `11858c7a7c67ba77...` |
| PDF | 3.946.443 B, SHA-256 `4d5c080931e84bef...` |
| Template | `article/article.docx` 894.262 B, tidak berubah |

Angka naskah: abstract 246 kata; body 7.566 kata inclusive (6.455 prosa);
42 referensi (41 DOI); 6 figur; 8 tabel naskah; 80 sitasi; 0 sitasi setelah
tanda baca; urutan kemunculan sitasi 1-42.

## 4. Risiko tersisa

1. **Figure 2 tetap dibatasi tinggi.** Figure 2 tampil 4,31 x 6,80 in agar
   tingginya tidak melewati batas halaman; teksnya 8,3 pt, jadi memenuhi
   ambang, tetapi bila editor menuntut lebar satu kolom penuh, diagram perlu
   layout dua kolom atau label lebih pendek.
2. **Whitespace minor.** Halaman 5 menyisakan sekitar 1,2 in karena Figure 2
   pindah halaman; halaman 13 menyisakan sekitar 2 in sebelum referensi. Tidak
   ada halaman kosong atau teks terpotong, tetapi keduanya belum dihilangkan.
3. **Pemeriksaan plagiarisme eksternal** belum dijalankan (tidak ada alat/akun
   Turnitin atau iThenticate di lingkungan ini). Sebagai layar risiko lokal,
   `scripts/FinalAudit/scan_verbatim_overlap.py` membandingkan badan naskah
   dengan 63 paper di `out/rag/` pada ambang 10 kata: **0 kecocokan**. Satu
   frasa 12 kata yang sebelumnya identik dengan abstrak JSON Tiles telah
   diparafrasa. Laporan: `drafts/final-audit/verbatim-overlap-2026-12-04.json`.
   Hasil ini bukan pengganti pemeriksaan Turnitin dan tidak boleh diklaim
   sebagai verdict bebas plagiarisme.
4. **Tanggal editorial** (Submitted/Revised/Accepted) masih placeholder.
