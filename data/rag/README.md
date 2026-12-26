# Article RAG chunks

Generated 2026-12-26 from `assets/papers/` with kordoc 4.25.19 (`--format chunks`).

| Path | Contents |
|---|---|
| `selected/` | Chunk JSON for 42 of 42 selected article references |
| `candidates/` | Chunk JSON for 13 downloaded JITK replacement candidates |
| `manifest.json` | Provenance: DOI, reference number, chunk count, SHA-256 of chunk and source paper |

Chunk files are byte-identical copies of `out/rag/<key>.chunks.json`; source papers remain in
`assets/papers/` (chunk-only copy to keep this repository lightweight).

All 42 selected references now have a downloaded source paper and a corresponding chunk file.

Notes:
- `10.17487_RFC8259.txt` was converted to DOCX before kordoc chunking; its chunks use `page: null`.
- `assets/bib/s10664-022-10250-2.bib` contains a duplicate DynQ entry; the PDF/chunk mapping
  uses `10.1007/s10664-022-10250-2` from the source PDF.
- The arXiv version of ref [42] (`10.48550/arxiv.2409.18836`) is chunked in `out/rag/` only;
  `selected/` uses the published version (`SchulzKumpel2025Constructing.chunks.json`).
