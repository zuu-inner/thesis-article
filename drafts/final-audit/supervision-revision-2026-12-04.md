# Revisi Bimbingan - 4 Desember 2026

Naskah: **"On-Demand JSON Parsing in Node.js Servers via WebAssembly: A Multi-Boundary Evaluation"**
Sumber keluhan: `data/bimbingan-tugas-akhir-transcribed.jsonl` (transkrip bimbingan).
Branch: `fix/article-supervision-revision` (basis `cb22c9c`), belum di-commit saat catatan ini ditulis.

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

| Figur | Perubahan | Ukuran kanvas (CSS px) | Tampil di DOCX |
|---|---|---|---|
| Figure 1 | Layout diubah dari rantai pipeline menjadi tiga kolom boundary paralel (A-C, D, E) karena kelima boundary adalah alternatif, bukan urutan; START/END ditambahkan; node evaluasi menyebut V8 sebagai baseline | 900 x 797 | 6,10 x 5,40 in, 1.328 dpi |
| Figure 2 | START/END ditambahkan; label run/round/parity gate dipertegas; node timestamp dihapus | 669 x 1.330 | 3,42 x 6,80 in, 1.760 dpi |
| Figure 3 | START/END ditambahkan; alur bootstrap dan tiga cabang interval dibuat eksplisit; label klaim dipertegas | 761 x 772 | 6,10 x 6,19 in, 1.123 dpi |

Figure 1 kini muat di halaman 4 bersama Table 1 dan paragrafnya. Figure 3 muat
di halaman 7 bersama teks Methods, sehingga tidak ada lagi halaman yang hanya
berisi figur. Halaman 10 dan 11 masih menyisakan whitespace (masing-masing
sekitar 3,4 in dan 2 in) karena Figure 5 dan Figure 6 tidak muat di sisa
halaman; tidak ada teks yang terpotong dan tidak ada halaman kosong.

## 3. Verifikasi

| Gate | Hasil |
|---|---|
| `scripts/Builder/verify_docx.py` | **14/14 PASS** |
| `scripts/FinalAudit/verify_final_manuscript.py` | **19/19 PASS**, 0 failed |
| Laporan validasi | `drafts/final-audit/validation-2026-12-04.json` |
| Halaman PDF | 16 |
| QA render | `drafts/qa-render/page-01..16.png` |
| DOCX | 4.024.213 B, SHA-256 `555b38e74ff310f2...` |
| PDF | 4.428.103 B, SHA-256 `5c90742afdb4fe9c...` |
| Template | `article/article.docx` 894.262 B, tidak berubah |

Angka naskah: abstract 246 kata; body 7.566 kata inclusive (6.455 prosa);
42 referensi (41 DOI); 6 figur; 8 tabel naskah; 80 sitasi; 0 sitasi setelah
tanda baca; urutan kemunculan sitasi 1-42.

## 4. Risiko tersisa

1. **Ukuran teks figur.** AVITEC meminta teks figur minimal 8-10 pt; figur
   Mermaid saat ini setara sekitar 6-7 pt pada ukuran tampil. Ini masalah
   pra-eksisting dan belum diperbaiki; jangan diklaim sudah memenuhi.
2. **Whitespace halaman 10-11** akibat penempatan Figure 5/6 yang tidak muat;
   dapat dipadatkan dengan mengubah ukuran chart, tetapi belum dilakukan agar
   data dan hash figur tidak berubah.
3. **Pemeriksaan plagiarisme** belum dijalankan (tidak ada alat/akun).
4. **Tanggal editorial** (Submitted/Revised/Accepted) masih placeholder.
