# Figure & Table Plan — AVITEC Article

> Stage 4. Setiap figur/tabel: sumber data (ledger/raw), generator, caption
> draft (English), dan aturan pelabelan. Semua angka traceable ke
> `evidence-ledger.csv` / raw exhibit (bukan laporan PR #79).
>
> **Status 2026-12-17:** isi diagram dan caption telah direvisi pada pass
> bimbingan; seluruh konektor alur kemudian diberi deskripsi proses singkat
> tanpa mengubah urutan semantik atau struktur START/END. Sumber kebenaran
> caption adalah `drafts/article-draft.md`; rincian perubahan awal ada di
> `drafts/final-audit/supervision-revision-2026-12-04.md`.

## A. Diagram (Mermaid → SVG, Pele) — `article/scripts/Grapher/diagram/`

CLI: `npm run Grapher -- <input.mmd> <output.svg> <theme.css>` (di
`article/scripts/`, tema `Grapher/themes/academic.css`). Master SVG berada di
`article/assets/images/fig*.svg`; rasterizer membaca dimensi intrinsik dari
root SVG. Singular folder `diagram/` (folder `diagrams/` plural kosong
didokumentasikan; tidak dipakai).

| File | Konten | Dipakai |
|---|---|---|
| `fig1-boundaries.mmd` | flowchart TD: satu request path di saq-report; toggle engine V8 JSON.parse vs ZE on-demand; tiga kolom boundary paralel (A–C access pattern, D repository, E HTTP endpoint); node evaluasi "Compare ZE against V8 ... V8 is the baseline"; setiap konektor berlabel proses; START/END | Fig. 1 (Methods §2.2) |
| `fig2-measurement-protocol.mmd` | flowchart: warmup → 15 round terukur dengan rotasi urutan path → agregasi round → parity gate phase E → raw exhibit + record → validator → evidence ledger; setiap konektor berlabel proses; START/END; tanpa node timestamp | Fig. 2 (Methods §2.3–2.4) |
| `fig3-decision-flow.mmd` | flowchart TD: round medians → estimand S → paired bootstrap (B = 10.000) → interval 95% → tiga cabang posisi interval terhadap 1 → claim discipline per cell; setiap konektor berlabel proses; START/END | Fig. 3 (Methods §2.4) |

Catatan: diagram digenerate dengan bantuan agent (AI-assisted) — dicantumkan
pada caption/declaration sesuai AI Policy. Sejak 2026-12-04 semua diagram
memakai node START/END berbentuk `([...])` dan tidak memakai em dash.

Ukuran final 2026-12-17 (kanvas CSS px, teks node dan label konektor efektif
pada ukuran tampil): Figure 1 714 x 780 (8,6 pt), Figure 2 500 x 827 (8,3 pt),
Figure 3 632 x 737 (9,3 pt); rasterisasi `--scale 10` menghasilkan
1.084-1.216 dpi. Chart Matplotlib memakai font dasar 10 pt dan tampil pada
8,4-8,8 pt.

## B. Chart (Matplotlib, bukan Seaborn) — `article/scripts/Charter/main.py`

Deterministik: CLI `python main.py --raw article/scripts/Charter/raw --out
article/drafts/charts --dpi 1000`; membaca CSV `raw/`, tanpa angka hardcode;
tema garis 1.0× selalu tampil; hasil negatif & ketidakpastian (CI) tampil.
Output PNG (raster, ≥1.000 dpi sesuai guideline AVITEC line-art) + SVG.

| Slug (raw dir) | Chart | Isi |
|---|---|---|
| `diagnostic-phase-speedup` | **Chart 1** — grouped bar (log y) per payload: 6 dokumen × (A,B,C) × 2 site; garis 1.0×; nilai <1 (ZE menang) & >1 (V8 menang) tampil | data.csv: phase,site,doc,point,lo,hi |
| `repository-phase-d-results` | **Chart 2** — forest plot D: 4 sel (dev/server × mongo-cache/file-store), point + CI 95%, garis 1.0× | data.csv: site,store,point,lo,hi |
| `http-endpoint-phase-e-results` | **Chart 3** — forest plot E: 3 run (dev ×2, server), point + CI, garis 1.0× | data.csv: site,run,point,lo,hi |

Caption final (English, ≤50 kata; sumber: `drafts/article-draft.md`):
- Fig. 4 (Chart 1): "Access-pattern boundaries A–C on both sites:
  per-document speedup S = T_V8/T_ZE over 15 paired rounds. Bars are point
  estimates; 95% CIs are in Tables 3–5. Bars below the dashed 1.0 line favor
  V8, above it the on-demand parser. Log scale. (Chart generated with AI
  assistance; archived exhibits.)"
- Fig. 5 (Chart 2): "Repository boundary (phase D): speedup with 95%
  paired-bootstrap CIs for the warmed Mongo canonical-bytes path and the
  file-store path on both sites. The file-store intervals include 1.0 (no
  advantage). (Chart generated with AI assistance; data from the archived
  exhibits.)"
- Fig. 6 (Chart 3): "HTTP endpoint GET /rekap (phase E): speedup for the two
  dev-device runs and the server run; intervals including 1.0 indicate that
  the advantage is not distinguishable at this design's precision. (Chart
  generated with AI assistance; data from the archived exhibits.)"

Caption Fig. 1–3 (diagram): lihat `%%FIGURE` di `drafts/article-draft.md`
(48, 38, dan 45 kata).

## C. Tabel (naskah)

| No | Judul | Isi | Sumber |
|---|---|---|---|
| T1 | Corpus `saq_payload_v1` | 6 dokumen, bytes, sha256 (disingkat), peran store | MANIFEST.json |
| T2 | Run provenance | run_id, site, commit, core/js/ABI, Node/V8, wasm sha (disingkat), class primary/supporting | ledger kolom 5–11 |
| T3 | Phase A results | per doc × site: point [CI] | ledger A rows |
| T4 | Phase B results | per doc × site: point [CI] | ledger B rows |
| T5 | Phase C results | per doc × site: point [CI] | ledger C rows |
| T6 | Phase D results | store × site: point [CI] + interpretasi | ledger D rows |
| T7 | Phase E results | 3 run: point [CI] (+ pooled convention footnote) | ledger E rows |
| T8 | Claim-boundary matrix | fase × apa yang diukur × klaim sah | outline §6 |

Format angka tabel: `2.88 [2.57, 3.05]` (2 desimal; S tanpa "×" di kolom, "×"
disebut di header: "Speedup S = T_V8/T_ZE").

## D. Aturan konsistensi

1. Semua "speedup" = S = T_V8/T_ZE (>1 = on-demand faster) — tidak pernah
   dibalik.
2. CI selalu dilampirkan untuk hasil inferensial (D, E); A–C deskriptif
   per-doc dengan CI tetap ditampilkan (hasil bootstrap sama prosedurnya).
3. Nilai <1 dilaporkan apa adanya (file-store, C reports/globalConfig).
4. Angka era Node 24 (2.85×/3.00×; server 1.30×) hanya muncul di Discussion
   sebagai narasi berlabel runtime lama — bukan bagian hasil.
5. Pooled-request convention (1.076/1.041/1.134) hanya sebagai catatan kaki T7.
