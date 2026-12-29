#!/usr/bin/env python3
"""Rebuild the Mendeley-enabled JITK submission copy from the canonical DOCX.

The canonical JITK build (``drafts/article-jitk.docx``) carries the current
manuscript prose, six figures, four tables, and the numbered OMML equation.
The author's Word file in ``Downloads`` carries the live Mendeley citation
content controls and bibliography field for the same 42 references.  This
helper injects those citation controls into the canonical build and wraps the
current reference paragraphs in the Mendeley bibliography control, so the
submission copy keeps both the verified JITK content and Mendeley editing
support.  The ``Downloads`` file is only read, never modified.

Usage:
    python scripts/Builder/build_jitk_mendeley_copy.py \
        --mendeley-base "C:/Users/ASUS/Downloads/Rafi Indra Pramudhito Zuhayr_Jurnal_JITK_V12.docx" \
        --output drafts/article-jitk-mendeley.docx
"""
from __future__ import annotations

import argparse
import base64
import copy
import json
import os
import re
import sys
import uuid
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
DEFAULT_MENDELEY = Path(r"C:\Users\ASUS\Downloads\Rafi Indra Pramudhito Zuhayr_Jurnal_JITK_V12.docx")
DEFAULT_OUTPUT = ROOT / "article" / "drafts" / "article-jitk-mendeley.docx"
CITATION_RE = re.compile(r"\[\d+\](?:,\s*\[\d+\])*")
REFERENCE_RE = re.compile(r"^\[\d+\]\t")
REFERENCE_ELEMENT_RE = re.compile(r"^\[\d+\]")
TAG_PREFIX = "MENDELEY_CITATION_v3_"


def _element_text(element) -> str:
    return "".join(node.text or "" for node in element.iter(qn("w:t")))


def _sdt_tag(element) -> str:
    tag = element.find(".//" + qn("w:tag"))
    return tag.get(qn("w:val"), "") if tag is not None else ""


def _collect_citation_controls(doc) -> dict[str, list]:
    """Return a reusable pool of Mendeley citation controls by display text."""
    pools: dict[str, list] = defaultdict(list)
    for paragraph in doc.paragraphs:
        for sdt in paragraph._p.findall(qn("w:sdt")):
            if not _sdt_tag(sdt).startswith(TAG_PREFIX):
                continue
            display = _element_text(sdt)
            if CITATION_RE.fullmatch(display):
                pools[display].append(copy.deepcopy(sdt))
    return pools


def _refresh_citation_identity(sdt, used_ids: set[int]) -> None:
    """Give a cloned citation control a unique Word id and Mendeley citation id."""
    sdtpr = sdt.find(qn("w:sdtPr"))
    if sdtpr is None:
        return
    id_elem = sdtpr.find(qn("w:id"))
    if id_elem is None:
        id_elem = OxmlElement("w:id")
        sdtpr.append(id_elem)
    while True:
        new_id = int(uuid.uuid4().int % 2_000_000_000) - 1_000_000_000
        if new_id not in used_ids:
            break
    used_ids.add(new_id)
    id_elem.set(qn("w:val"), str(new_id))

    tag = sdtpr.find(qn("w:tag"))
    if tag is None:
        return
    value = tag.get(qn("w:val"), "")
    if not value.startswith(TAG_PREFIX):
        return
    try:
        payload = json.loads(base64.b64decode(value[len(TAG_PREFIX):]).decode("utf-8"))
    except Exception:
        return
    payload["citationID"] = f"MENDELEY_CITATION_{uuid.uuid4()}"
    encoded = base64.b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii")
    tag.set(qn("w:val"), TAG_PREFIX + encoded)


def _clone_citation_control(pools: dict[str, list], display: str, used_ids: set[int], used_counts: dict[str, int]):
    """Pop or deep-copy a Mendeley citation control whose visible text matches."""
    pool = pools.get(display)
    if not pool:
        raise ValueError(f"no Mendeley citation field for display text {display!r}")
    count = used_counts[display]
    used_counts[display] = count + 1
    sdt = copy.deepcopy(pool[count] if count < len(pool) else pool[0])
    sdtpr = sdt.find(qn("w:sdtPr"))
    id_elem = sdtpr.find(qn("w:id")) if sdtpr is not None else None
    current_id = int(id_elem.get(qn("w:val"))) if id_elem is not None and id_elem.get(qn("w:val")) else None
    # First use of a distinct original control keeps its original identity.
    if current_id is None or current_id in used_ids or count >= len(pool):
        _refresh_citation_identity(sdt, used_ids)
    else:
        used_ids.add(current_id)
    return sdt


def _make_text_run(template_run, text: str):
    run = copy.deepcopy(template_run)
    for child in list(run):
        if child.tag != qn("w:rPr"):
            run.remove(child)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    return run


def _wrap_paragraph_citations(paragraph, pools, used_ids, used_counts) -> int:
    wrapped = 0
    runs = [child for child in paragraph._p if child.tag == qn("w:r")]
    for run in runs:
        text = "".join(t.text or "" for t in run.findall(qn("w:t")))
        if not text:
            continue
        matches = list(CITATION_RE.finditer(text))
        if not matches:
            continue
        parent = run.getparent()
        index = parent.index(run)
        replacements = []
        cursor = 0
        for match in matches:
            if match.start() > cursor:
                replacements.append(_make_text_run(run, text[cursor:match.start()]))
            replacements.append(_clone_citation_control(
                pools, match.group(0), used_ids, used_counts))
            wrapped += 1
            cursor = match.end()
        if cursor < len(text):
            replacements.append(_make_text_run(run, text[cursor:]))
        parent.remove(run)
        for offset, element in enumerate(replacements):
            parent.insert(index + offset, element)
    return wrapped


def _wrap_references_in_mendeley_bibliography(doc) -> int:
    body = doc.element.body
    heading = None
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == "REFERENCE":
            heading = paragraph._p
            break
    if heading is None:
        raise ValueError("REFERENCE heading not found in canonical document")
    references = []
    sibling = heading.getnext()
    while sibling is not None:
        if sibling.tag == qn("w:p") and REFERENCE_ELEMENT_RE.match(_element_text(sibling)):
            references.append(sibling)
        elif sibling.tag == qn("w:sectPr"):
            break
        sibling = sibling.getnext()
    if len(references) != 42:
        raise ValueError(f"expected 42 references, found {len(references)}")

    sdt = OxmlElement("w:sdt")
    sdtpr = OxmlElement("w:sdtPr")
    tag = OxmlElement("w:tag")
    tag.set(qn("w:val"), "MENDELEY_BIBLIOGRAPHY")
    sdtpr.append(tag)
    id_elem = OxmlElement("w:id")
    id_elem.set(qn("w:val"), str(int(uuid.uuid4().int % 2_000_000_000) - 1_000_000_000))
    sdtpr.append(id_elem)
    sdt.append(sdtpr)
    content = OxmlElement("w:sdtContent")
    sdt.append(content)

    anchor = references[0]
    anchor.addprevious(sdt)
    for reference in references:
        content.append(reference)
    return len(references)


def build(canonical: Path, mendeley_base: Path, output: Path) -> dict[str, int]:
    canonical_doc = Document(str(canonical))
    mendeley_doc = Document(str(mendeley_base))

    pools = _collect_citation_controls(mendeley_doc)
    used_ids: set[int] = set()
    used_counts: dict[str, int] = defaultdict(int)

    expected = sum(
        len(CITATION_RE.findall(p.text))
        for p in canonical_doc.paragraphs
        if not REFERENCE_RE.match(p.text)
    )
    wrapped = 0
    for paragraph in canonical_doc.paragraphs:
        if REFERENCE_RE.match(paragraph.text):
            continue
        wrapped += _wrap_paragraph_citations(
            paragraph, pools, used_ids, used_counts)
    if wrapped != expected:
        raise ValueError(f"wrapped {wrapped} citations but expected {expected}")

    references = _wrap_references_in_mendeley_bibliography(canonical_doc)

    output.parent.mkdir(parents=True, exist_ok=True)
    canonical_doc.save(str(output))
    return {"citations": wrapped, "references": references, "figures": len(canonical_doc.inline_shapes)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=ROOT / "article" / "drafts" / "article-jitk.docx")
    parser.add_argument("--mendeley-base", type=Path, default=DEFAULT_MENDELEY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    report = build(args.canonical, args.mendeley_base, args.output)
    print(f"saved: {args.output} ({args.output.stat().st_size} B)")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
