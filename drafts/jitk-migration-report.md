# Laporan Migrasi Naskah ke Template JITK

Tanggal: 29 Desember 2026

Sumber kebenaran isi AVITEC tetap `drafts/article-draft.md` (arsip penuh,
17 halaman). Varian JITK ringkas bersumber dari `drafts/article-jitk.md`.
Template pristine: `Template_Jurnal_JITK_Nusa_Mandiri_V12.docx` (SHA-256
`c3fdcfae22fc9f4ed38eabfbbddc7b1bde961a0a647a224f1d7ef9ac863ff199`, tidak
diubah). Arsip AVITEC `article.docx` dan `drafts/article-draft-template.docx`
tidak disentuh.

## 1. Keputusan dan hasil akhir

Keputusan pemilik (26 Desember 2026): **Opsi A** untuk referensi JITK dan
**Opsi 2** untuk panjang naskah.

- **Opsi A — penggantian 17 referensi pra-2022.** Tujuh belas referensi
  bertahun 2015–2021 diganti artikel primer 2022–2026 yang mendukung klaim
  yang sama. Jumlah referensi tetap 42; seluruh sitasi tetap urut 1..42 pada
  kemunculan pertama. Kesarjanaan referensi menjadi **42/42 (100%) bertahun
  2022–2026** (39 artikel jurnal + 3 inproceedings), melampaui syarat minimal
  80%.
- **Opsi 2 — varian JITK ringkas terpisah.** Naskah AVITEC penuh dipertahankan
  sebagai arsip (17 halaman, 19/19 check PASS). Varian JITK
  `drafts/article-jitk.md` dipadatkan menjadi **8 halaman A4** (6–8 halaman
  termasuk gambar, tabel, dan pustaka) dengan **4.518 kata** (≥3.500 kata).
- **Pemulihan gambar (29 Desember 2026).** Menindaklanjuti catatan dosen
  pembimbing bahwa Figure 2 dan chart evaluasi hilang, varian JITK kini memuat
  enam gambar sesuai urutan AVITEC: Figure 1 diagram batas eksekusi, Figure 2
  flowchart protokol pengukuran, Figure 3 flowchart alur inferensi, serta
  Figure 4–6 chart hasil fase A–C, fase D, dan fase E. Dua flowchart dibuat
  ringkas dan bebas rumus dari generator SVG deterministik baru
  (`scripts/Grapher/build_jitk_diagrams.py`); tiga chart diregenerasi khusus
  profil `jitk` dari CSV. Naskah AVITEC beserta chart aslinya tidak diubah.

## 2. Pipeline dan output

```powershell
cd article
python scripts/Grapher/build_jitk_diagrams.py
python scripts/Charter/main.py --profile jitk --dpi 600 --format png,svg
python scripts/Builder/build_docx_jitk.py
pwsh -File scripts/Builder/export_pdf.ps1 `
  -Docx drafts/article-jitk.docx `
  -Pdf drafts/article-jitk.pdf
python scripts/FinalAudit/verify_jitk_manuscript.py
# salinan kirim Word/Mendeley (opsional, membaca file Downloads tanpa mengubahnya)
python scripts/Builder/build_jitk_mendeley_copy.py
```

Output:

- `drafts/article-jitk.md` — sumber naskah JITK ringkas.
- `drafts/article-jitk.docx` — naskah JITK dua kolom dari template resmi.
- `drafts/article-jitk.pdf` — hasil ekspor Word COM (8 halaman).
- `drafts/article-jitk-mendeley.docx` — salinan kirim dengan citation control
  dan bibliography field Mendeley dari file Downloads, tetap 8 halaman.
- `drafts/final-audit/validation-jitk.json` — laporan verifikasi (22 check,
  tanpa check gagal).

Builder JITK menyalin template lalu mengisi: judul 14 pt bold, penulis dan
afiliasi, lisensi CC BY-NC 4.0 dan banner jurnal (dari template), abstrak
218 kata, 5 kata kunci, heading wajib, 6 gambar dan 4 tabel dengan caption
`Figure N.`/`Table N.` maksimal 96 karakter tanpa notasi rumus serta 10 baris
`Source: (Research Results, 2026)`, satu persamaan display bernomor (1) berupa
objek OMML Cambria Math 14 pt, bagian penutup, dan 42 referensi IEEE. Seluruh
paragraf dan caption bebas rumus; rumus hanya hadir di equation.
Baris riwayat artikel dibaca dari `%%HISTORY` (fallback ke field `history` di
`metadata.json`): `Submitted: 26 December 2026, Revised: —, Accepted: —,
Published: —.` Bagian Author Contributions memuat kontribusi CRediT penulis
tunggal (Conceptualization, Methodology, Software, Validation, Formal
analysis, Investigation, Data curation, Writing – original draft, Writing –
review & editing, Visualization).

Catatan teknis: template JITK asli memiliki `w14:paraId` duplikat di
`footer1.xml`/`footer2.xml`. Builder memperbaiki duplikasi itu pada salinan
output tanpa mengubah file template. Blok gambar/tabel lebar yang berurutan
dikelompokkan dalam satu section satu kolom agar tidak menyisakan kolom
setengah kosong; prose tetap dua kolom. Blok `%%FIGCOL|` merender gambar lebar
kolom (2,95 inci) di dalam alur dua kolom tanpa section break, dengan gambar,
baris Source, dan caption dijaga menyatu; `%%FIGURE|` tetap untuk Figure 1
lebar penuh. Blok `%%EQ|` diangkat menjadi paragraf equation display dengan tab
kanan 4320 twips dan nomor `(1)`, mengikuti pola paragraf equation template.
`export_pdf.ps1` mengubah path `-Docx`/`-Pdf` relatif menjadi absolut sebelum
memanggil Word COM.

## 3. Struktur varian JITK ringkas

Varian ringkas mempertahankan abstrak 218 kata, seluruh 42 referensi, urutan
bagian wajib, dan semua angka/klaim kunci sebagai naskah AVITEC. Yang berbeda
hanya pemadatan dan pemilihan tampilan:

- **Prose**: total PDF 4.518 kata (≥3.500 kata), tetap memuat 42 sitasi dan
  seluruh angka hasil utama; semua rumus/notasi matematis di paragraf diganti
  uraian kata, dan satu-satunya rumus berada di equation bernomor (1).
- **Gambar**: Figure 1 = diagram tiga batas eksekusi dan lima fase (lebar penuh
  6,0 inci); Figure 2 = flowchart protokol pengukuran dan provenance (warmup,
  15 paired rounds, parity gate, raw exhibit, bootstrap berpasangan) dan
  Figure 3 = flowchart alur inferensi (ratio of medians, paired bootstrap,
  claim rule), keduanya flowchart ringkas bebas rumus berlebar kolom 2,95 inci
  yang diregenerasi deterministik oleh `scripts/Grapher/build_jitk_diagrams.py`
  ke `drafts/charts/jitk/fig2-measurement-protocol.{svg,png}` (1800×1500) dan
  `fig3-decision-flow.{svg,png}` (1800×1596); Figure 4–6 = chart hasil fase
  A–C, fase D, dan fase E yang diregenerasi dari CSV `scripts/Charter/raw/`
  dengan profil `jitk` ke `drafts/charts/jitk/` (lebar kolom 2,95 inci, label
  bebas notasi rumus, 600 dpi). Sumber AVITEC dan chart aslinya tetap utuh.
- **Tabel**: Table 1–4 = fase A (full materialization), fase B (partial
  projection), fase C (selective traversal), dan fase D (repository); masing-
  masing sel memuat speedup ratio dan 95% CI, dengan header `speedup [CI]`.
  Caption tabel memakai uraian kata, maksimal 96 karakter, tanpa notasi rumus
  (misalnya `Phase A (full materialization): speedup ratio and 95% CI by
  document and site.`). Tabel fase E AVITEC dilepas; tiga run fase E tetap
  dilaporkan lengkap di teks dan Figure 6 (speedup ratio dan 95% CI, termasuk
  catatan rasio pooled-request legacy sebagai deskriptif).
- **Bagian penutup**: Declaration of AI Use, Author Contributions, Data and
  Supplementary Materials, Funding, Conflict of Interest Statement.

## 4. Opsi A — 17 referensi pengganti

| No. | Pengganti (DOI) | Tahun |
|---:|---|---:|
| [1] | 10.1145/3859866 | 2026 |
| [3] | 10.1002/spe.3420 | 2025 |
| [4] | 10.1145/3589323 | 2023 |
| [5] | 10.1145/3589281 | 2023 |
| [7] | 10.1016/j.is.2023.102183 | 2023 |
| [8] | 10.1145/3626732 | 2023 |
| [9] | 10.1007/s00778-023-00784-2 | 2023 |
| [10] | 10.1145/3725329 | 2025 |
| [14] | 10.1007/s10619-023-07433-1 | 2024 |
| [17] | 10.3390/computers13040089 | 2024 |
| [18] | 10.1016/j.bdr.2022.100352 | 2023 |
| [21] | 10.1002/spe.3198 | 2023 |
| [22] | 10.1002/spe.70079 | 2026 |
| [27] | 10.1002/spe.70056 | 2026 |
| [38] | 10.1007/s10664-022-10162-1 | 2022 |
| [39] | 10.1016/j.jss.2022.111294 | 2022 |
| [40] | 10.1007/s10664-022-10250-2 | 2023 |

Distribusi tahun 42 referensi akhir:

| Tahun | Jumlah |
|---|---:|
| 2026 | 8 |
| 2025 | 11 |
| 2024 | 5 |
| 2023 | 12 |
| 2022 | 6 |

Bib kanonik `article/data/bib/cites.bib` (42 entri) dan snapshot provenance
diregenerasi dari root commit `1fbdbd434c95cd66d75c33f4606f27ce071c189d`
(`assets/bib/cites.bib`, 86 entri). Verifikasi
`verify_bibliography_snapshot.py` lulus 16/16 check; sha256 snapshot
`f32b73c722fd0babcc5a38a9324c28173f7d27e372143502ba1137b33b533e6d`.
Registry Crossref mencatat 83 hasil untuk 41 DOI unik (ref [42] arXiv tidak
punya DOI).

## 5. Hasil verifikasi JITK

`verify_jitk_manuscript.py`: **22 check PASS, 0 FAIL**
(`drafts/final-audit/validation-jitk.json`).

- Template pristine utuh; judul 11 kata (≤14); abstrak 218 kata; 5 kata
  kunci (≥5).
- Urutan bagian wajib sesuai template.
- `Figure 1–6`, `Table 1–4`, 10 baris Source, 1 objek OMML, body dua kolom.
- Caption maksimal 87 karakter (≤96), seluruh caption bebas rumus, dan tidak
  ada pelanggaran rumus di paragraf atau tabel.
- Equation display bernomor (1) berdiri sendiri, seluruh run matematikanya
  Cambria Math 14 pt (10 run), dengan tab kanan untuk nomor.
- Resolusi efektif: Figure 1 1.279,8 dpi; Figure 2–3 610,2 dpi; Figure 4
  678,6 dpi; Figure 5 607,8 dpi; Figure 6 632,9 dpi (semua ≥300 dpi; logo CC
  template tidak dihitung).
- PDF 8 halaman (6–8), 4.518 kata (≥3.500), memuat seluruh referensi
  [1]..[42], gambar, tabel, dan deklarasi AI.
- Kesarjanaan referensi 42/42 = 100% (≥80%).

Naskah AVITEC penuh tetap lolos `verify_final_manuscript.py` 19/19 check
(17 halaman; laporan `drafts/final-audit/validation-2026-12-26.json`).

## 6. Chunking kordoc dan korpus `data/rag`

Penggantian 17 PDF di `assets/papers/` di-chunk memakai kordoc CLI 4.25.19
(`--format chunks`) agar skema keluaran persis kompatibel dengan `out/rag`.
`out/rag` kini memuat 90 file `*.chunks.json`; 17 file baru ditambahkan tanpa
menimpa 81 file lama.

`article/data/rag/` diregenerasi dalam mode ringan (hanya chunk JSON
byte-identical, manifest, README; PDF tetap di `assets/papers/` dengan SHA-256
di manifest):

- `selected/` — 42/42 chunk referensi aktif tersedia, byte-identical dengan
  `out/rag`.
- `candidates/` — 3 kandidat tidak terpakai: `10.1145/3715322`,
  `10.1007/s13222-022-00425-y`, `10.1109/TSE.2024.3380836`.
- `manifest.json` — counts `selected_total: 42`, `selected_chunk_available: 42`,
  `selected_missing_source: 0`, `jitk_candidates: 3`,
  `copied_chunk_files: 45`, `out_rag_total_chunks_files: 90`.

Anomali yang dicatat: ref [18] di-chunk dari PDF `j.bdr.2022.100352_MANUSCRIPT.pdf`
(versi manuskrip); ref [42] (arXiv) hanya ada di `out/rag` dan tidak
diduplikasi ke `article/data/rag`.

## 7. Sisa tindak lanjut

- Tanggal Revised/Accepted/Published masih `—` dan akan diisi editor/OJS;
  Submitted diisi 26 Desember 2026.
- Pengiriman ke OJS JITK dan nomor artikel belum dilakukan.
- Varian JITK ringkas kini memuat seluruh gambar yang dikeluhkan dosen
  pembimbing: Figure 2–3 flowchart protokol/inferensi dan Figure 4–6 chart
  fase A–C, D, dan E; tabel fase E AVITEC tidak dibuat ulang karena tiga run
  fase E sudah dilaporkan lengkap di teks dan Figure 6. Bukti lengkap tetap di
  naskah AVITEC arsip dan exhibit terarsip.
- Salinan kirim `drafts/article-jitk-mendeley.docx` dibuat dari build kanonik
  ditambah citation control Mendeley (57 kontrol untuk 42 referensi) dan
  bibliography field dari
  `C:\Users\ASUS\Downloads\Rafi Indra Pramudhito Zuhayr_Jurnal_JITK_V12.docx`
  (file Downloads hanya dibaca, tidak diubah). Hasil ekspor Word: 8 halaman,
  7 inline shape (logo + 6 gambar), 4.518 kata, 42 referensi.
- Tidak ada gambar/tabel hasil crop; semua gambar berupa objek gambar inline
  Word (satu diagram lebar penuh, dua flowchart dan tiga chart lebar kolom),
  semua tabel berupa tabel Word asli, satu persamaan berupa objek OMML display
  bernomor (1) Cambria Math 14 pt, dan paragraf serta caption bebas rumus
  dengan caption maksimal 96 karakter.
