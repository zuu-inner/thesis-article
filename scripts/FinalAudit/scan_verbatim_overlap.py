#!/usr/bin/env python3
"""Scan the manuscript for verbatim overlap with the local paper corpus.

This is a risk screen, not a plagiarism verdict. It compares the body of
``article/drafts/article-draft.md`` against the extracted text chunks in
``out/rag/*.chunks.json`` and reports every run of at least ``--words``
consecutive tokens that also occurs in a source. Common academic phrasing is
filtered out by the shingle length; matches still need human review because a
short formulaic sequence can coincide with a paper without being copied.

The screen covers the local literature corpus only. It cannot replace
Turnitin/iThenticate or a web-scale similarity service, so a clean result is
reported as "no detected verbatim overlap with the local corpus", never as
"plagiarism-free".

Usage (from the workspace root)::

    python article/scripts/FinalAudit/scan_verbatim_overlap.py

The JSON report is written to
``article/drafts/final-audit/verbatim-overlap-<date>.json``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import date
from pathlib import Path

WORKSPACE = Path(
    os.environ.get(
        "THESIS_WORKSPACE_ROOT",
        Path(__file__).resolve().parents[3],
    )
).resolve()
ARTICLE = WORKSPACE / "article"
MANUSCRIPT = ARTICLE / "drafts" / "article-draft.md"
RAG_DIR = WORKSPACE / "out" / "rag"
OUT_DIR = ARTICLE / "drafts" / "final-audit"

TOKEN_RE = re.compile(r"[^A-Za-z0-9]+")
CITATION_RE = re.compile(r"\[[0-9, ]+\]")


def normalize(text: str) -> list[str]:
    text = re.sub(r"<[^>]+>", " ", text)
    text = CITATION_RE.sub(" ", text)
    return TOKEN_RE.sub(" ", text).lower().split()


def body_tokens() -> list[str]:
    text = MANUSCRIPT.read_text(encoding="utf-8")
    for marker in ("\n# REFERENCE", "\n## REFERENCES", "\n# References"):
        if marker in text:
            text = text.split(marker)[0]
            break
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
        and not line.strip().startswith(("%%", "|", "#"))
    ]
    return normalize(
        " ".join(lines).replace("`", " ")
    )


def scan(threshold: int) -> dict:
    tokens = body_tokens()
    index: dict[str, list[int]] = {}
    for i in range(len(tokens) - threshold + 1):
        index.setdefault(" ".join(tokens[i : i + threshold]), []).append(i)

    matches = []
    sources = sorted(RAG_DIR.glob("*.chunks.json"))
    for path in sources:
        chunks = json.loads(path.read_text(encoding="utf-8"))
        for chunk in chunks:
            chunk_tokens = normalize(chunk.get("text") or "")
            hits = [
                j
                for j in range(len(chunk_tokens) - threshold + 1)
                if " ".join(chunk_tokens[j : j + threshold]) in index
            ]
            if not hits:
                continue
            starts, prev = [hits[0]], hits[0]
            for j in hits[1:]:
                if j != prev + 1:
                    starts.append(j)
                prev = j
            for a in starts:
                # Extend the run while the next window still matches.
                b = a + threshold
                while b < len(chunk_tokens) and " ".join(
                    chunk_tokens[b - threshold + 1 : b + 1]
                ) in index:
                    b += 1
                matches.append(
                    {
                        "source": path.name.removesuffix(".chunks.json"),
                        "page": chunk.get("page"),
                        "words": b - a,
                        "phrase": " ".join(chunk_tokens[a:b]),
                    }
                )

    matches.sort(key=lambda m: (-m["words"], m["source"]))
    return {
        "threshold_words": threshold,
        "manuscript": str(MANUSCRIPT.relative_to(WORKSPACE)).replace("\\", "/"),
        "manuscript_sha256": hashlib.sha256(MANUSCRIPT.read_bytes()).hexdigest(),
        "manuscript_tokens": len(tokens),
        "sources_scanned": len(sources),
        "matches": matches,
        "limitations": (
            "Local corpus only (out/rag/*.chunks.json); not a Turnitin/"
            "iThenticate or web-scale check. No match is not a "
            "plagiarism-free verdict."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--words", type=int, default=10, help="shingle length in tokens")
    parser.add_argument("--out", type=Path, default=None, help="report path")
    args = parser.parse_args()

    report = scan(args.words)
    out = args.out or OUT_DIR / f"verbatim-overlap-{date.today():%Y-%m-%d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"tokens={report['manuscript_tokens']} "
        f"sources={report['sources_scanned']} "
        f"threshold={args.words} matches={len(report['matches'])}"
    )
    for match in report["matches"][:10]:
        print(f"- {match['words']}w {match['source']} p.{match['page']}: {match['phrase'][:160]}")
    print(f"report -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
