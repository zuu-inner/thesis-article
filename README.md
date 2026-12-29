# Repository Artikel Thesis

Repository ini memuat sumber naskah, pipeline pembangkitan DOCX/PDF, data
evidence, dan audit naskah artikel original research. Repo ini dipisah dari
workspace riset `v5` karena memiliki siklus release dan reviewer yang berbeda,
tetapi tetap dapat dipasang sebagai submodule pada path `article/` di workspace
`v5`.

## Peta repository

| Path | Peran |
|---|---|
| `drafts/article-draft.md` | Sumber kebenaran isi naskah AVITEC (arsip penuh) |
| `drafts/article-jitk.md` | Sumber naskah varian JITK ringkas (8 halaman) |
| `drafts/final-audit/` | Audit editorial, statistik, literatur, dan artefak |
| `scripts/Builder/` | Build DOCX, ekspor PDF, finalisasi, dan verifikasi |
| `scripts/Ledger/` | Evidence ledger dan rekalkulasi statistik |
| `scripts/Charter/` | Data serta generator chart |
| `scripts/Grapher/` | Diagram Mermaid, SVG master, dan rasterisasi |
| `scripts/Literature/` | Filter bibliografi kanonik, matriks, dan verifikasi DOI |
| `scripts/FinalAudit/` | Gerbang audit independen |
| `data/` | Data turunan dan provenance evidence |
| `assets/` | Gambar, SVG master, dan evidence visual |
| `article.docx` | Template AVITEC pristine; tidak boleh ditimpa |
| `metadata.json` | Metadata naskah dan identitas penulis |

## Kebutuhan workspace riset

Default toolchain artikel membaca research workspace dari posisi submodule
`v5/article/`. Untuk checkout mandiri, set workspace root secara eksplisit:

```powershell
$env:THESIS_WORKSPACE_ROOT = 'D:\path\to\v5'
```

Build reproducible membutuhkan Python dan, untuk build DOCX/PDF, Word COM pada
Windows. `node_modules/` hanya diperlukan untuk renderer diagram.

## Pipeline build

```powershell
# 1) rasterisasi master SVG figur pada resolusi submission
python scripts/Grapher/rasterize_diagrams.py --scale 10

# 2) build DOCX dari template resmi
python scripts/Builder/build_docx.py

# 3) ekspor PDF melalui Word COM
pwsh -File scripts/Builder/export_pdf.ps1

# 4) finalisasi metadata, pulihkan resolusi figur, dan render QA
python scripts/Builder/finalize_pdf.py

# 5) validasi independen naskah final
python scripts/FinalAudit/verify_final_manuscript.py
```

Audit naskah terkini berada di
`drafts/final-audit/validation-2026-12-26.json` (AVITEC, 19/19 check PASS);
provenance bibliografi terkini berada di
`drafts/final-audit/bibliography-provenance-2026-11-26.md`. Laporan migrasi
JITK ada di `drafts/jitk-migration-report.md`.

### Figur 1–2 dari PowerPoint (300 dpi)

```powershell
python scripts/Grapher/build_ppt_diagrams.py
pwsh -File scripts/Grapher/export_ppt_diagrams.ps1
```

Sumber diagram ada di `scripts/Grapher/diagram_src/`; ekspor menghasilkan
`scripts/Grapher/diagram/fig1-boundaries.png` dan
`fig2-measurement-protocol.png` pada 1200 dpi melalui PowerPoint COM.

### Naskah format JITK

```powershell
python scripts/Grapher/build_jitk_diagrams.py
python scripts/Charter/main.py --profile jitk --dpi 600 --format png,svg
python scripts/Builder/build_docx_jitk.py
pwsh -File scripts/Builder/export_pdf.ps1 `
  -Docx article/drafts/article-jitk.docx `
  -Pdf article/drafts/article-jitk.pdf
python scripts/FinalAudit/verify_jitk_manuscript.py
# salinan kirim Word/Mendeley (opsional)
python scripts/Builder/build_jitk_mendeley_copy.py
```

Template JITK pristine ada di `Template_Jurnal_JITK_Nusa_Mandiri_V12.docx`;
output `drafts/article-jitk.docx/.pdf` tidak menimpa arsip AVITEC maupun
template. Varian ringkas bersumber dari `drafts/article-jitk.md` dan lolos
`verify_jitk_manuscript.py` 22/22 check: 8 halaman A4, 4.518 kata, 6 gambar
(Figure 1 diagram batas, Figure 2–3 flowchart protokol dan inferensi, Figure
4–6 chart hasil fase A–C/D/E), 4 tabel, 10 baris Source, satu equation OMML
display bernomor (1) Cambria Math 14 pt, paragraf dan caption bebas rumus
dengan caption maksimal 96 karakter, serta 42 referensi seluruhnya bertahun
2022–2026. Dua flowchart JITK digenerate deterministik oleh
`scripts/Grapher/build_jitk_diagrams.py`; tiga chart JITK diregenerasi dari CSV
`scripts/Charter/raw/` ke `drafts/charts/jitk/` sehingga arsip AVITEC tetap
utuh. `scripts/Builder/build_jitk_mendeley_copy.py` menghasilkan salinan kirim
`drafts/article-jitk-mendeley.docx` (8 halaman, 6 gambar, citation control dan
bibliography field Mendeley) dari build kanonik tanpa mengubah file Downloads.
Detail ada di `drafts/jitk-migration-report.md`.

### Slide alur berpikir

```powershell
python scripts/Presentation/build_thinking_flow.py
pwsh -File scripts/Presentation/export_pptx_pdf.ps1
```

Output: `presentation/ze-thinking-flow.pptx` dan `.pdf` (10 slide, 16:9).

## Provenance snapshot

Snapshot awal repo ini berasal dari working tree artikel pada 2026-11-25 dan
mengacu pada workspace riset commit `a1fad918a7fccb6464722ac35723c29800ba7849`.
Snapshot bibliografi aktif sekarang dibuat ulang sebagai filter terverifikasi
dari registri kanonik root commit
`1fbdbd434c95cd66d75c33f4606f27ce071c189d`.

Template AVITEC `article.docx` harus mempertahankan SHA-256 awalnya; file
tersebut adalah artefak pristine, bukan output build.

## Bibliografi kanonik

`data/bib/article-selection.json` adalah manifest eksplisit untuk 42 referensi
artikel dan alasan terpilih/tidaknya terhadap 86 entri registri kanonik. File
`data/bib/cites.bib` adalah hasil filter, bukan sumber kebenaran; provenance
lengkap ada di `data/bib/cites.bib.provenance.json`. Hash SHA-256 untuk artefak
teks turunan dihitung setelah normalisasi EOL ke LF sehingga checkout Windows
dan Unix menghasilkan provenance yang sama. Generator dan audit juga menulis
artefak teks tracked dengan newline LF eksplisit agar status Git tetap bersih.

Untuk checkout sebagai submodule, jalankan dari root workspace:

```powershell
python article/scripts/Literature/build_matrix.py `
  --source-commit 1fbdbd434c95cd66d75c33f4606f27ce071c189d
python article/scripts/Literature/build_bibliography_snapshot.py `
  --source-commit 1fbdbd434c95cd66d75c33f4606f27ce071c189d
python article/scripts/FinalAudit/verify_bibliography_snapshot.py `
  --source-commit 1fbdbd434c95cd66d75c33f4606f27ce071c189d
```

Untuk checkout mandiri, set `THESIS_WORKSPACE_ROOT` lebih dahulu. Gunakan
`--refresh` atau `--refresh-doi <doi>` hanya ketika registry DOI perlu
diperbarui; hasil registry yang sudah terverifikasi digunakan sebagai cache.

## Git

- Branch perubahan tidak pernah langsung diarahkan ke `main`.
- Gunakan Conventional Commits (`type(scope): subject`).
- Raw evidence workspace riset tetap berada di repo `v5`; repo ini menyimpan
  salinan turunan, ledger, dan provenance yang diperlukan untuk audit naskah.
