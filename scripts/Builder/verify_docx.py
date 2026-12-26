#!/usr/bin/env python3
"""Read-only verification of the assembled AVITEC DOCX.

The checks cover editorial content, OOXML package integrity, and fidelity to
the pristine AVITEC template's styles, numbering, section geometry, tables,
and reference formatting.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import zipfile
from pathlib import Path

from docx import Document
from lxml import etree

try:
    from avitec_ooxml import (
        NS,
        W_NS,
        numbering_fingerprint,
        package_parts,
        section_geometry,
        sha256_file,
        style_fingerprints,
        validate_package,
    )
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from avitec_ooxml import (
        NS,
        W_NS,
        numbering_fingerprint,
        package_parts,
        section_geometry,
        sha256_file,
        style_fingerprints,
        validate_package,
    )

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
ART = ROOT / "article"
DOCX = ART / "drafts" / "article-draft.docx"
TEMPLATE = ART / "article.docx"
PLACEHOLDERS = (
    "Second Author", "Third Author", "First Author",
    "RESEARCH METHODS", "REVIEW METHODOLOGY",
    "[used / did not use]", "November 2, 2026",
    "December 10, 2026", "December 15, 2026", "Lasmadi",
)
NOTE_PREFIX = "Note. The legacy pooled-request median ratios"
TEMPLATE_SHA256 = "9d540bd02c2eea55d04b9776ffbc611aa189d8e4fa52b1419f694eb1c1d6e942"
TEMPLATE_BYTES = 894262


def _table_profiles(path: Path) -> list[dict]:
    profiles: list[dict] = []
    with zipfile.ZipFile(path) as archive:
        root = etree.fromstring(archive.read("word/document.xml"))
    body = root.find("w:body", NS)
    if body is None:
        return profiles
    for table in body.findall("w:tbl", NS):
        properties = table.find("w:tblPr", NS)
        style = properties.find("w:tblStyle", NS) if properties is not None else None
        borders = properties.find("w:tblBorders", NS) if properties is not None else None
        grid = table.find("w:tblGrid", NS)
        profiles.append({
            "style": style.get(f"{{{W_NS}}}val") if style is not None else None,
            "borders": {
                etree.QName(border).localname: border.get(f"{{{W_NS}}}val")
                for border in borders
            } if borders is not None else {},
            "columns": len(grid.findall("w:gridCol", NS)) if grid is not None else 0,
        })
    return profiles


def _reference_format(path: Path) -> tuple[int, int]:
    document = Document(path)
    references = [paragraph for paragraph in document.paragraphs
                  if re.match(r"^\[\d+\]\s", paragraph.text.strip())]
    matching = 0
    for paragraph in references:
        ppr = paragraph._p.pPr
        if ppr is None:
            continue
        indent = ppr.find(qn := f"{{{W_NS}}}ind")
        alignment = ppr.find(f"{{{W_NS}}}jc")
        if (indent is not None and indent.get(f"{{{W_NS}}}hanging") == "640"
                and alignment is not None
                and alignment.get(f"{{{W_NS}}}val") == "both"):
            matching += 1
    return len(references), matching


def verify(docx_path: Path, template_path: Path) -> list[tuple[str, bool, str]]:
    document = Document(docx_path)
    properties = document.core_properties
    with zipfile.ZipFile(docx_path) as archive:
        body = archive.read("word/document.xml").decode("utf-8", "ignore")
        footnotes = archive.read("word/footnotes.xml").decode("utf-8", "ignore")
        settings = archive.read("word/settings.xml").decode("utf-8", "ignore")

    checks: list[tuple[str, bool, str]] = []
    checks.append(("title from metadata", bool(properties.title) and
                   "On-Demand JSON Parsing" in properties.title, properties.title[:70]))
    checks.append(("author from metadata", properties.author ==
                   "Rafi Indra Pramudhito Zuhayr", properties.author))
    checks.append(("subject not template 'Title'", properties.subject != "Title", properties.subject))
    checks.append(("keywords set", bool(properties.keywords), properties.keywords[:60]))
    checks.append(("no placeholder text",
                   not any(placeholder in body for placeholder in PLACEHOLDERS),
                   str([placeholder for placeholder in PLACEHOLDERS
                        if placeholder in body])))
    checks.append(("no footnote references",
                   "footnoteReference" not in body,
                   str(body.count("footnoteReference"))))
    checks.append(("no numbered footnotes",
                   not re.search(r'w:id="[1-9]\d*"', footnotes), "footnotes.xml"))
    checks.append(("no highlight markup", "w:highlight" not in body,
                   str(body.count("w:highlight"))))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    note_hits = [index for index, text in enumerate(paragraphs)
                 if text.startswith(NOTE_PREFIX)]
    checks.append(("Table 7 note present", len(note_hits) == 1, str(len(note_hits))))
    if note_hits:
        following = paragraphs[note_hits[0] + 1:note_hits[0] + 3]
        checks.append(("note before Discussion",
                       any(text.strip().upper() == "DISCUSSION" for text in following),
                       " | ".join(text[:40] for text in following)))
    all_text = "\n".join(
        [paragraph.text for paragraph in document.paragraphs] +
        [cell.text for table in document.tables for row in table.rows for cell in row.cells])
    stale = (
        "baseline spends 15", "on-demand path reaches S = 0.04",
        "Footnote (legacy", "Second Author", "Third Author",
    )
    checks.append(("no stale interpretation/placeholder in body",
                   not any(text in all_text for text in stale),
                   str([text for text in stale if text in all_text])))
    checks.append(("corrected A–C interpretation present",
                   "15–23×" in all_text, "15–23× found"))
    checks.append(("9 docx tables (info + 8)", len(document.tables) == 9,
                   str(len(document.tables))))

    template_hash = sha256_file(template_path)
    checks.append(("template pristine hash and size",
                   template_hash == TEMPLATE_SHA256
                   and template_path.stat().st_size == TEMPLATE_BYTES,
                   f"{template_hash[:16]} / {template_path.stat().st_size} B"))

    package_errors = validate_package(docx_path)
    checks.append(("OOXML package valid", not package_errors,
                   "; ".join(package_errors) if package_errors else "PASS"))

    template_parts = set(package_parts(template_path))
    output_parts = set(package_parts(docx_path))
    missing_parts = sorted(template_parts - output_parts)
    checks.append(("all template package parts preserved", not missing_parts,
                   str(missing_parts)))

    template_styles = style_fingerprints(template_path)
    output_styles = style_fingerprints(docx_path)
    style_differences = sorted(
        style_id for style_id in set(template_styles) & set(output_styles)
        if template_styles[style_id] != output_styles[style_id]
    )
    checks.append(("template styles semantically unchanged",
                   set(template_styles) == set(output_styles)
                   and not style_differences,
                   str(style_differences or len(output_styles))))

    checks.append(("template numbering semantically unchanged",
                   numbering_fingerprint(template_path)
                   == numbering_fingerprint(docx_path), "numbering.xml"))

    checks.append(("A4 section geometry unchanged",
                   section_geometry(template_path) == section_geometry(docx_path),
                   str(section_geometry(docx_path))))

    checks.append(("picture compression disabled",
                   "doNotAutoCompressPictures" in settings, "settings.xml"))

    table_profiles = _table_profiles(docx_path)
    expected_borders = {"top": "single", "bottom": "single", "insideH": "single"}
    data_tables = table_profiles[1:]
    checks.append(("data tables use AVITEC prototype borders",
                   len(data_tables) == 8
                   and all(table["borders"] == expected_borders
                           for table in data_tables),
                   str([table["borders"] for table in data_tables])))
    checks.append(("data tables do not use generic Table Grid",
                   all(table["style"] != "TableGrid" for table in data_tables),
                   str([table["style"] for table in data_tables])))
    checks.append(("front-matter table geometry preserved",
                   bool(table_profiles)
                   and table_profiles[0]["style"] is None
                   and table_profiles[0]["borders"] == expected_borders,
                   str(table_profiles[0] if table_profiles else "missing")))

    reference_count, reference_format_count = _reference_format(docx_path)
    checks.append(("42 reference paragraphs", reference_count == 42,
                   str(reference_count)))
    checks.append(("reference paragraphs clone template format",
                   reference_count == 42 and reference_format_count == 42,
                   f"{reference_format_count}/{reference_count} hanging+justified"))
    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docx", type=Path, default=DOCX,
                        help="generated DOCX to verify")
    parser.add_argument("--template", type=Path, default=TEMPLATE,
                        help="pristine AVITEC template")
    args = parser.parse_args(argv)
    docx_path = args.docx.resolve()
    template_path = args.template.resolve()
    if not docx_path.is_file():
        parser.error(f"DOCX not found: {docx_path}")
    if not template_path.is_file():
        parser.error(f"template not found: {template_path}")

    checks = verify(docx_path, template_path)
    failed = 0
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
        failed += int(not ok)
    print(f"RESULT: {len(checks) - failed}/{len(checks)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
