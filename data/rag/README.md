# Article RAG chunks

Generated 2026-12-26 from `assets/papers/` with kordoc 4.25.19 (`--format chunks`).

| Path | Contents |
|---|---|
| `selected/` | Chunk JSON for 42 of 42 selected article references |
| `candidates/` | Chunk JSON for 3 unused JITK replacement candidates |
| `manifest.json` | Provenance: DOI, reference number, chunk count, SHA-256 of chunk and source paper |

Chunk files are byte-identical copies of `out/rag/<key>.chunks.json`; source papers remain in
`assets/papers/` (chunk-only copy to keep this repository lightweight).

All 42 selected references have a downloaded source paper and a corresponding chunk file.
The 17 pre-2022 references were replaced by 2022–2026 journal articles (recency 42/42), and
the matching chunks were added to `out/rag/` without overwriting older files (90 chunk files
in total). Three candidates remain unused (`10.1145/3715322`, `10.1007/s13222-022-00425-y`,
and `10.1109/TSE.2024.3380836`).

Notes:
- `10.17487_RFC8259.txt` is no longer selected; selected papers are provided as PDF.
- Ref [18] (`10.1016/j.bdr.2022.100352`) uses the accepted manuscript PDF
  `assets/papers/j.bdr.2022.100352_MANUSCRIPT.pdf`; metadata was verified through Crossref.
- The arXiv version of ref [42] (`10.48550/arxiv.2409.18836`) is chunked in `out/rag/` only;
  `selected/` uses the published version (`SchulzKumpel2025Constructing.chunks.json`).
