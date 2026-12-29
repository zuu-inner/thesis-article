#!/usr/bin/env python3
"""Inspect the pristine AVITEC DOCX as an OOXML package.

The template is first treated as a ZIP archive and, when requested, extracted
into a temporary inspection directory.  The XML parts are parsed with lxml so
the report describes the actual style, numbering, section, table, and header
contracts used by the official template.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from docx import Document

from avitec_ooxml import (
    NS,
    W_NS,
    extract_package,
    package_parts,
    section_geometry,
    sha256_file,
    style_summary,
    validate_package,
)

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
ART = ROOT / "article"
DEFAULT_TEMPLATE = ART / "article.docx"
DEFAULT_EXTRACT = ART / ".temp" / "avitec-template"


def _paragraphs_xml(path: Path) -> list[dict[str, Any]]:
    from lxml import etree
    import zipfile

    result: list[dict[str, Any]] = []
    with zipfile.ZipFile(path) as archive:
        root = etree.fromstring(archive.read("word/document.xml"))
    body = root.find("w:body", NS)
    if body is None:
        return result
    paragraph_index = 0
    table_index = 0
    for child in body:
        local = etree.QName(child).localname
        if local == "p":
            style = child.find("w:pPr/w:pStyle", NS)
            text = "".join(child.xpath(".//w:t/text()", namespaces=NS)).strip()
            result.append({
                "kind": "paragraph",
                "index": paragraph_index,
                "style_id": style.get(f"{{{W_NS}}}val", "") if style is not None else "",
                "text": text,
            })
            paragraph_index += 1
        elif local == "tbl":
            rows = child.findall("w:tr", NS)
            columns = len(child.findall("w:tblGrid/w:gridCol", NS))
            result.append({
                "kind": "table",
                "index": table_index,
                "rows": len(rows),
                "columns": columns,
            })
            table_index += 1
    return result


def inspect(path: Path, extract_dir: Path | None = None) -> dict[str, Any]:
    document = Document(path)
    styles = style_summary(path)
    paragraphs = _paragraphs_xml(path)
    errors = validate_package(path)
    extracted: list[str] = []
    if extract_dir is not None:
        extracted = extract_package(path, extract_dir)

    return {
        "file": str(path),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "package_parts": package_parts(path),
        "package_part_count": len(package_parts(path)),
        "extracted_to": str(extract_dir) if extract_dir is not None else None,
        "extracted_parts": extracted,
        "core_properties": {
            "title": document.core_properties.title,
            "author": document.core_properties.author,
            "subject": document.core_properties.subject,
            "keywords": document.core_properties.keywords,
            "template": getattr(document.core_properties, "template", ""),
        },
        "sections": section_geometry(path),
        "styles_count": len(styles),
        "styles": styles,
        "paragraph_style_usage": dict(Counter(
            item["style_id"] or "(direct formatting)"
            for item in paragraphs
            if item["kind"] == "paragraph"
        )),
        "body_structure": paragraphs,
        "tables": [item for item in paragraphs if item["kind"] == "table"],
        "inline_shapes": len(document.inline_shapes),
        "validation_errors": errors,
    }


def _print_summary(report: dict[str, Any]) -> None:
    print(f"file: {report['file']}")
    print(f"bytes: {report['bytes']}")
    print(f"sha256: {report['sha256']}")
    print(f"package parts: {report['package_part_count']}")
    if report["extracted_to"]:
        print(f"extracted to: {report['extracted_to']}")
    print(f"styles: {report['styles_count']}")
    print(f"sections: {len(report['sections'])}")
    for index, section in enumerate(report["sections"]):
        print(f"  section {index}: {section}")
    print("paragraph styles in use:")
    for style_id, count in sorted(report["paragraph_style_usage"].items()):
        print(f"  {style_id}: {count}")
    print("tables:")
    for table in report["tables"]:
        print(f"  {table}")
    if report["validation_errors"]:
        print("validation errors:")
        for error in report["validation_errors"]:
            print(f"  FAIL {error}")
    else:
        print("package validation: PASS")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=DEFAULT_TEMPLATE,
        help=f"DOCX template to inspect (default: {DEFAULT_TEMPLATE})",
    )
    parser.add_argument(
        "--extract",
        action="store_true",
        help="extract the OOXML package for inspection",
    )
    parser.add_argument(
        "--extract-dir",
        type=Path,
        default=DEFAULT_EXTRACT,
        help=f"extraction directory (default: {DEFAULT_EXTRACT})",
    )
    parser.add_argument(
        "--json",
        type=Path,
        help="write the complete inspection report as JSON",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="suppress the human-readable summary",
    )
    args = parser.parse_args(argv)

    path = args.path.resolve()
    if not path.is_file():
        parser.error(f"template not found: {path}")
    extract_dir = args.extract_dir.resolve() if args.extract else None
    report = inspect(path, extract_dir)
    if not args.quiet:
        _print_summary(report)
    if args.json:
        output = args.json.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"report: {output}")
    return 1 if report["validation_errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
