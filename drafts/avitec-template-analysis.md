# Analisis Template AVITEC dan Bukti Refactor Pipeline DOCX

Tanggal analisis: 2026-12-19
Repo: `article/` (branch `fix/article-supervision-revision`, belum di-commit)

Dokumen ini merekam kontrak OOXML yang diambil dari template resmi
`article/article.docx` dan bukti bahwa builder baru
(`scripts/Builder/build_docx.py` + `scripts/Builder/avitec_ooxml.py`)
menghasilkan kandidat dari template pristine, bukan menyalin naskah kanonik.

## 1. Identitas template pristine

| Field | Nilai |
|---|---|
| Path | `article/article.docx` |
| Ukuran | `894,262` byte |
| SHA-256 | `9d540bd02c2eea55d04b9776ffbc611aa189d8e4fa52b1419f694eb1c1d6e942` |
| Perlakuan | read-only; tidak pernah ditimpa oleh build/verifikasi |

`verify_docx.py` mengunci hash dan ukuran di atas pada setiap eksekusi. Kandidat
tidak boleh lolos bila template berubah.

## 2. Inventaris paket OOXML

Template memiliki **41 package part**, semuanya dipertahankan di kandidat
(0 part hilang). Isi penting:

- Main document: `word/document.xml` + rels.
- Styles & numbering: `word/styles.xml` (107 style), `word/numbering.xml`.
- Section/header/footer: `word/header1.xml`, `word/header2.xml`,
  `word/header3.xml`, `word/footer1.xml`, termasuk rels masing-masing.
- Tema & font: `word/theme/theme1.xml`, `word/fontTable.xml`,
  `word/webSettings.xml`.
- Settings & glossary: `word/settings.xml`, `word/glossary/*`,
  `word/webextensions/*`, `word/customizations.xml`.
- Custom XML: `customXml/item1.xml` + rels + `itemProps1.xml`.
- Metadata: `docProps/core.xml`, `docProps/app.xml`, `docProps/custom.xml`.
- Media template: `image1.png`–`image5.png`, `image2.jpeg`, `hdphoto1.wdp`,
  `image6.png` (logo/header dan aset template lain).

Kandidat menambah **6 part media** untuk gambar naskah:
`word/media/image7.png`–`word/media/image12.png`. Tidak ada part template
yang dihapus atau diganti namanya.

## 3. Kontrak styles dan numbering

- `word/styles.xml`: **107 style**; fingerprint semantik (id, tipe, based-on,
  font, ukuran, bold/italic, alignment, numId/ilvl) identik dengan template.
  Builder memakai style ID persis dari template (`ArticleType`, `Title`,
  `Author`, `Affiliation`, `Heading1`–`Heading3`, `Text`, `Figure`, `Caption`,
  `Captionfortable`, `Keywords`, `Abstract`, `ReferenceHead`, `Table`, dan
  seterusnya) — tidak ada style baru atau fallback nama style.
- `word/numbering.xml`: definisi numbering identik secara semantik. Penomoran
  heading tetap otomatis dari template; penomoran referensi sengaja literal
  (`[1]`–`[42]`) mengikuti prototipe template.

## 4. Geometri halaman dan header/footer

Section `w:sectPr` kandidat identik dengan template:

| Properti | Nilai |
|---|---|
| `pgSz` | `11907 × 16840` twips (A4), `code=9` |
| `pgMar` | top `1559`, right `1418`, bottom `1276`, left `1559` |
| `header` / `footer` / `gutter` | `510` / `856` / `0` |
| `pgNumType` | `start=1` |
| `cols` | `space=720` |
| `titlePg` | ada (halaman judul memakai header pertama) |
| `docGrid` | `linePitch=360` |
| Headers | `even` `rId22`, `default` `rId23`, `first` `rId25` |
| Footer | `even` `rId24` |

`word/settings.xml` juga mempertahankan `doNotAutoCompressPictures` sehingga
Word tidak menurunkan resolusi gambar saat menyimpan atau mengekspor.

## 5. Prototipe tabel AVITEC

### 5.1 Tabel data (tabel contoh ke-2 di template)

`tblPr` prototipe:

- `tblW` = `6090` `dxa`, `jc` = `center`, `tblLayout` = `fixed`.
- `tblBorders` hanya `top`, `bottom`, dan `insideH` — semuanya
  `single`, `sz=4`, `color=auto`. **Tidak ada** border kiri/kanan/vertikal
  dan **tidak ada** `w:tblStyle` `TableGrid`.
- `tblLook` `val=0000` (tanpa banding baris/kolom).

Sel header (`tr[0]`):

- `tcBorders`: `bottom` `single sz=4` (garis bawah header).
- `vAlign` = `center`.
- Paragraf `jc` = `center`.

Sel body:

- `tcBorders`: `bottom` `nil` (garis horizontal antarbaris berasal dari
  `insideH` tabel).
- Tanpa `vAlign`; lebar kolom dihitung builder dari geometri halaman, bukan
  disalin mentah dari kolom contoh.

Builder mengkloning `tblPr`, `trPr` (header row), `tcPr` header/body, dan
`pPr` prototipe sel; lebar kolom dihitung ulang dan ditulis ke `tcW`.
Semua 8 tabel data kandidat memiliki `tblBorders` `{top, bottom, insideH}`,
tanpa `TableGrid`.

### 5.2 Tabel front matter

Tabel 4 baris × 3 kolom dipertahankan sebagai struktur prototipe:
`tblW=8931 dxa`, `tblBorders` `{top, bottom, insideH}`, `tblLook=04A0`
(`firstRow=1`, `firstColumn=1`), tanpa `TableGrid`. Isi Artikel Info,
Abstract, Keywords, dan Corresponding Author diisi dari metadata/naskah;
segmentasi paragraf front matter sengaja mengikuti sel template.

## 6. Prototipe paragraf referensi

Template memuat prototipe referensi di dalam `w:sdt`:

- `pPr`: `autoSpaceDE=0`, `autoSpaceDN=0`, `ind hanging=640`,
  `jc=both`.
- `rPr`: `noProof`, `color=000000`, `lang=en-US` (plus `szCs` pada pPr).
- Angka rujukan ditulis literal sebagai run `[n]`, bukan field numbering
  otomatis; run judul/venue dapat italic sesuai entri.

Kandidat menghasilkan **42 paragraf referensi** dengan pola
hanging+justified yang sama (`42/42` cek `verify_docx.py`), dan 42 entri
`[1]`–`[42]` berurutan. Entri DOI `10.1109/ACCESS...` tetap memakai
kapitalisasi naskah/bib apa adanya.

## 7. Perubahan pipeline

| File | Perubahan |
|---|---|
| `scripts/Builder/avitec_ooxml.py` | Modul baru: ekstraksi aman template, fingerprint style/numbering, geometri section, validasi relasi paket, `paraId`, profil tabel/referensi, validasi paket. |
| `scripts/Builder/build_docx.py` | Refactor menjadi template-driven: membuka `article.docx` sebagai basis, mengkloning `tblPr`/`tcPr`/`vAlign`/`pPr` tabel front matter dan tabel data, mengkloning format paragraf referensi, mempertahankan seluruh part template, menambah media gambar, mendukung path output kandidat. |
| `scripts/Builder/verify_docx.py` | Cek baru: hash/ukuran template, integritas paket, 41 part template, 107 style semantik, numbering, geometri A4, border AVITEC vs `TableGrid`, 42 format referensi, 6 gambar/8 tabel data. |
| `scripts/Builder/inspect_template.py` | Dukungan `--extract`, laporan JSON semantik, inventaris part, penggunaan style, dan validasi. |
| `scripts/FinalAudit/verify_final_manuscript.py` | Argumen `--docx`, `--pdf`, `--report` agar dapat mengaudit kandidat tanpa menyentuh artefak kanonik. |
| `scripts/Builder/finalize_pdf.py` | Argumen `--docx`, `--pdf`, `--qa-dir` (sudah ada) untuk kandidat. |
| `scripts/requirements-docx.txt` | Pin `python-docx==1.2.0`, `lxml==6.1.3`. |

## 8. Bukti validasi kandidat dan promosi

Kandidat dibangun sebagai `article/drafts/article-draft-template.docx` dan
`article/drafts/article-draft-template.pdf`, diverifikasi, lalu dipromosikan
(dikopi byte-identik) ke nama kanonik setelah semua gate lulus. Kandidat
asalnya tetap disimpan sebagai bukti.

| Artefak | Ukuran | SHA-256 |
|---|---|---|
| DOCX kandidat / kanonik | `4,220,195` B | `83ca1ad021ff273f9d2bedd37dba852b1bc8ad273908dd6b70656b665def5c76` |
| PDF kandidat / kanonik | `4,463,509` B | `3cdd74d4f798db19992efbe9193fa1c5a0e89186d33c21958bc1af0c00975a5f` |

Karena promosi dilakukan dengan salinan byte-identik, hash kandidat dan
kanonik sama persis. Hasil gate:

- `verify_docx.py --docx drafts/article-draft-template.docx`: **25/25 PASS**
  (termasuk hash template pristine, validasi paket OOXML, 107 style, 41 part,
  geometri A4, border AVITEC, tanpa `TableGrid`, 42 referensi hanging+justified).
- `verify_final_manuscript.py --docx ... --pdf ...`: **19/19 PASS**
  (laporan `drafts/final-audit/validation-2026-12-19-template.json`).
- Setelah promosi, `verify_docx.py` pada artefak kanonik: **25/25 PASS**;
  `verify_final_manuscript.py` kanonik: **19/19 PASS**
  (laporan `drafts/final-audit/validation-2026-12-19.json`).
- Ekspor PDF via Word COM (`export_pdf.ps1`) berhasil tanpa prompt repair;
  `finalize_pdf.py` memulihkan resolusi asli 6 gambar dan merender 17 halaman
  QA di `drafts/qa-render-template/`.
- Resolusi gambar pada DOCX kandidat: 1084–1216 dpi (semua ≥ 1000 dpi).
- Inspeksi visual 17 halaman QA: front matter, running head, nomor halaman,
  heading, gambar, tabel (garis horizontal saja, split Table 1/Tabel 2 dengan
  header berulang), referensi, dan deklarasi render tanpa terpotong.
- Perbandingan isi body dengan kanonik: identik; perbedaan hanya segmentasi
  paragraf front matter (history, keywords, corresponding author) sesuai sel
  template.

## 9. Batasan dan keputusan terbuka

- Lebar kolom tabel dihitung dari geometri halaman, bukan lebar contoh
  template; border dan prototipe sel mengikuti template.
- Builder mengkloning `tcBorders` dan `vAlign` sel; run formatting khusus
  (mis. superscript/italic di tabel contoh) tidak dipaksakan ke isi tabel
  naskah karena sel diisi sebagai teks biasa.
- Promosi sudah dilakukan (salinan byte-identik) setelah seluruh gate dan
  inspeksi visual lulus; verifier kanonik sudah dijalankan ulang dan lulus
  25/25 serta 19/19.
