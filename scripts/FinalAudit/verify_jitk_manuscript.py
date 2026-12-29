#!/usr/bin/env python3
"""Validate the JITK manuscript DOCX/PDF and write a machine-readable report.

Checks the template invariants, front matter, required sections, captions and
source lines, caption length/formula rules, formula-free prose, JITK-compliant
OMML equations, image resolution, reference recency, and PDF page count. Exit
code is non-zero when a hard check fails.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
import pymupdf

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "article"
TEMPLATE = ART / "Template_Jurnal_JITK_Nusa_Mandiri_V12.docx"
DEFAULT_DOCX = ART / "drafts" / "article-jitk.docx"
DEFAULT_PDF = ART / "drafts" / "article-jitk.pdf"
REPORT = ART / "drafts" / "final-audit" / "validation-jitk.json"
EXPECTED_TEMPLATE_SHA256 = (
    "c3fdcfae22fc9f4ed38eabfbbddc7b1bde961a0a647a224f1d7ef9ac863ff199"
)
FIGURE_COUNT = 4
TABLE_COUNT = 4
EXPECTED_SOURCE_LINES = FIGURE_COUNT + TABLE_COUNT
MIN_PDF_WORDS = 3500
MAX_CAPTION_CHARS = 96
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
OMATH_TAG = f"{{{M_NS}}}oMath"
MRUN_TAG = f"{{{M_NS}}}r"
MT_TAG = f"{{{M_NS}}}t"
FORMULA_PATTERNS = [
    ("math_symbol", re.compile(r"[=<>≤≥×±÷θΣ∑√∞^]")),
    ("latex", re.compile(r"\\(?:frac|sqrt|sum|median|times)\b")),
    ("subscripted_variable", re.compile(r"\b[TSB]_[A-Za-z0-9]")),
    ("standalone_S", re.compile(r"\bS\b")),
]
REQUIRED_SECTIONS = [
    "INTRODUCTION",
    "MATERIALS AND METHODS",
    "RESULTS AND DISCUSSION",
    "CONCLUSION",
    "DECLARATION OF AI USE",
    "AUTHOR CONTRIBUTIONS",
    "FUNDING",
    "CONFLICT OF INTEREST STATEMENT",
    "REFERENCE",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_formula_hits(text: str) -> list[str]:
    hits: list[str] = []
    for _name, pattern in FORMULA_PATTERNS:
        hits.extend(match.group(0) for match in pattern.finditer(text))
    return sorted(set(hits))


def collect_formula_violations(doc) -> list[dict]:
    """Check body prose and tables for formulas, excluding reference entries."""
    violations: list[dict] = []
    seen: set[tuple[str, tuple[str, ...]]] = set()

    def inspect(text: str) -> None:
        stripped = text.strip()
        if not stripped or re.match(r"^\[\d+\]\t", stripped):
            return
        hits = find_formula_hits(stripped)
        if not hits:
            return
        key = (stripped, tuple(hits))
        if key in seen:
            return
        seen.add(key)
        violations.append({"text": stripped[:180], "hits": hits})

    for paragraph in doc.paragraphs:
        inspect(paragraph.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    inspect(paragraph.text)
    return violations


def inspect_equations(doc) -> tuple[int, list[dict], bool, list[str]]:
    """Verify editable OMML display equations use Cambria Math 14 pt."""
    body = doc.element.body
    math_elements = body.findall(".//" + OMATH_TAG)
    details: list[dict] = []
    issues: list[str] = []
    numbers: list[int] = []

    for index, omath in enumerate(math_elements, start=1):
        paragraph = omath.getparent()
        while paragraph is not None and paragraph.tag != qn("w:p"):
            paragraph = paragraph.getparent()
        if paragraph is None:
            issues.append(f"equation {index}: no containing paragraph")
            continue
        direct = omath.getparent() is paragraph
        if not direct:
            issues.append(f"equation {index}: OMML is nested rather than a display object")
        outside_text = "".join(
            element.text or ""
            for element in paragraph.findall(".//" + qn("w:t"))
        ).strip()
        number_match = re.fullmatch(r"\((\d+)\)", outside_text)
        number = int(number_match.group(1)) if number_match else None
        if number is None:
            issues.append(
                f"equation {index}: not a standalone numbered display equation "
                f"(outside text={outside_text!r})")
        else:
            numbers.append(number)
        right_tab = False
        ppr = paragraph.find(qn("w:pPr"))
        if ppr is not None:
            tabs = ppr.find(qn("w:tabs"))
            if tabs is not None:
                right_tab = any(
                    tab.get(qn("w:val")) == "right"
                    for tab in tabs.findall(qn("w:tab"))
                )
        if not right_tab:
            issues.append(f"equation {index}: missing right-aligned number tab")

        math_runs = omath.findall(".//" + MRUN_TAG)
        font_ok = True
        size_ok = True
        for run in math_runs:
            rpr = run.find(qn("w:rPr"))
            rfonts = rpr.find(qn("w:rFonts")) if rpr is not None else None
            if rfonts is None or any(
                rfonts.get(qn(attr)) != "Cambria Math"
                for attr in ("w:ascii", "w:hAnsi", "w:cs")
            ):
                font_ok = False
            sz = rpr.find(qn("w:sz")) if rpr is not None else None
            szcs = rpr.find(qn("w:szCs")) if rpr is not None else None
            if (sz is None or sz.get(qn("w:val")) != "28"
                    or szcs is None or szcs.get(qn("w:val")) != "28"):
                size_ok = False
        if not math_runs:
            issues.append(f"equation {index}: no editable math runs")
        if not font_ok:
            issues.append(f"equation {index}: math runs are not Cambria Math")
        if not size_ok:
            issues.append(f"equation {index}: math runs are not 14 pt")
        math_text = "".join(
            element.text or ""
            for element in omath.findall(".//" + MT_TAG)
        )
        details.append({
            "number": number,
            "math_text": math_text,
            "standalone_display": direct and number is not None,
            "right_tab": right_tab,
            "math_run_count": len(math_runs),
            "cambria_math_14pt": font_ok and size_ok,
        })

    if not math_elements:
        issues.append("no OMML equation found")
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        issues.append(f"equation numbers are not sequential: {numbers}")
    compliant = bool(math_elements) and not issues
    return len(math_elements), details, compliant, issues


def inspect_docx(path: Path) -> dict:
    doc = Document(path)
    paragraphs = doc.paragraphs
    texts = [p.text.strip() for p in paragraphs if p.text.strip()]
    full_text = "\n".join(texts)

    abstract = ""
    for p in paragraphs:
        if p.text.strip().startswith("Abstract\u2014") or p.text.strip().startswith("Abstract\u2014 "):
            abstract = p.text.split("\u2014", 1)[1].strip()
            break
    title = next((p.text.strip() for p in paragraphs if p.text.strip()), "")

    headings_order = []
    for text in texts:
        if text in REQUIRED_SECTIONS and text not in headings_order:
            headings_order.append(text)
    sections_ok = headings_order == REQUIRED_SECTIONS

    figures = [int(m.group(1)) for t in texts
               if (m := re.match(r"^Figure (\d+)\.", t))]
    tables = [int(m.group(1)) for t in texts
              if (m := re.match(r"^Table (\d+)\.", t))]
    source_lines = full_text.count("Source: (Research Results, 2026)")
    captions = [
        t for t in texts
        if re.match(r"^(?:Figure|Table) \d+\.", t)
    ]
    caption_details = [
        {
            "text": caption,
            "length": len(caption),
            "formula_hits": find_formula_hits(caption),
        }
        for caption in captions
    ]
    formula_violations = collect_formula_violations(doc)
    eq_count, equation_details, equations_compliant, equation_issues = (
        inspect_equations(doc)
    )
    column_sections = []
    for sect in doc.element.body.findall(".//" + qn("w:sectPr")):
        cols = sect.find(qn("w:cols"))
        column_sections.append(int(cols.get(qn("w:num"))) if cols is not None and cols.get(qn("w:num")) else 1)
    two_column_sections = sum(1 for num in column_sections if num == 2)

    image_details = []
    for shape in doc.inline_shapes:
        width_in = shape.width.inches
        height_in = shape.height.inches
        blip = shape._inline.find(".//" + qn("a:blip"))
        embed = blip.get(qn("r:embed")) if blip is not None else None
        part = doc.part.related_parts.get(embed) if embed else None
        pixels = None
        if part is not None:
            try:
                from PIL import Image
                import io
                with Image.open(io.BytesIO(part.blob)) as img:
                    pixels = img.size
            except Exception:
                pixels = None
        eff_dpi = (pixels[0] / width_in) if pixels and width_in else None
        image_details.append({
            "width_in": round(width_in, 2),
            "height_in": round(height_in, 2),
            "pixels": list(pixels) if pixels else None,
            "effective_dpi": round(eff_dpi, 1) if eff_dpi else None,
        })

    keywords_line = next((t for t in texts if t.startswith("Keywords:")), "")
    keywords = [k.strip() for k in keywords_line.replace("Keywords:", "").rstrip(".").split(",") if k.strip()]

    refs = [t for t in texts if re.match(r"^\[\d+\]\t", t)]
    years = []
    for ref in refs:
        ym = re.findall(r"\b((?:19|20)\d{2})\b", ref)
        years.append(int(ym[-1]) if ym else None)
    recent_5 = sum(1 for y in years if y is not None and y >= 2022)
    recent_6 = sum(1 for y in years if y is not None and y >= 2021)

    return {
        "title": title,
        "title_words": len(title.split()),
        "abstract_words": len(abstract.split()),
        "abstract_paragraphs": 1 if abstract else 0,
        "keywords": keywords,
        "keyword_count": len(keywords),
        "required_sections": headings_order,
        "required_sections_ok": sections_ok,
        "figures": figures,
        "tables": tables,
        "source_lines": source_lines,
        "captions": caption_details,
        "caption_count": len(caption_details),
        "caption_max_length": max(
            (item["length"] for item in caption_details), default=0
        ),
        "captions_formula_free": all(
            not item["formula_hits"] for item in caption_details
        ),
        "formula_violations": formula_violations,
        "paragraphs_formula_free": not formula_violations,
        "equations_omml": eq_count,
        "equation_details": equation_details,
        "equation_compliance_issues": equation_issues,
        "equations_jitk_compliant": equations_compliant,
        "column_sections": column_sections,
        "two_column_sections": two_column_sections,
        "inline_shapes": len(doc.inline_shapes),
        "images": image_details,
        "min_effective_dpi": min(
            (i["effective_dpi"] for i in image_details
             if i["effective_dpi"] and i["width_in"] >= 1.5),
            default=None,
        ),
        "reference_count": len(refs),
        "references_2022_plus": recent_5,
        "references_2021_plus": recent_6,
        "references_2022_plus_pct": round(100 * recent_5 / len(refs), 1) if refs else 0,
        "references_2021_plus_pct": round(100 * recent_6 / len(refs), 1) if refs else 0,
        "reference_years": years,
        "core_properties": {
            "title": doc.core_properties.title,
            "author": doc.core_properties.author,
            "subject": doc.core_properties.subject,
        },
    }


def inspect_pdf(path: Path) -> dict:
    pdf = pymupdf.open(path)
    text = "\n".join(page.get_text() for page in pdf)
    page_count = len(pdf)
    pdf.close()
    return {
        "pages": page_count,
        "words": len(text.split()),
        "has_all_references": all(f"[{n}]" in text for n in range(1, 43)),
        "has_all_figures": all(f"Figure {n}." in text for n in range(1, FIGURE_COUNT + 1)),
        "has_all_tables": all(f"Table {n}." in text for n in range(1, TABLE_COUNT + 1)),
        "has_ai_declaration": "DECLARATION OF AI USE" in text,
        "has_journal_banner": "P-ISSN" in text and "JITK" in text,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docx", type=Path, default=DEFAULT_DOCX)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args(argv)

    docx_info = inspect_docx(args.docx)
    pdf_info = inspect_pdf(args.pdf)
    template_hash = sha256(TEMPLATE)

    checks = {
        "template_untouched": template_hash == EXPECTED_TEMPLATE_SHA256,
        "title_le_14_words": docx_info["title_words"] <= 14,
        "abstract_le_250_words": docx_info["abstract_words"] <= 250,
        "keywords_at_least_5": docx_info["keyword_count"] >= 5,
        "required_sections_in_order": docx_info["required_sections_ok"],
        "figures_complete_and_numbered": docx_info["figures"] == list(range(1, FIGURE_COUNT + 1)),
        "tables_complete_and_numbered": docx_info["tables"] == list(range(1, TABLE_COUNT + 1)),
        "source_lines_match_graphics": docx_info["source_lines"] == EXPECTED_SOURCE_LINES,
        "captions_at_most_96_chars": (
            docx_info["caption_count"] == EXPECTED_SOURCE_LINES
            and docx_info["caption_max_length"] <= MAX_CAPTION_CHARS
        ),
        "captions_formula_free": docx_info["captions_formula_free"],
        "paragraphs_formula_free": docx_info["paragraphs_formula_free"],
        "editable_equations_present": docx_info["equations_omml"] > 0,
        "equations_jitk_compliant": docx_info["equations_jitk_compliant"],
        "two_column_body": docx_info["two_column_sections"] >= 1,
        "images_at_least_300_dpi": (docx_info["min_effective_dpi"] or 0) >= 300,
        "pdf_references_complete": pdf_info["has_all_references"],
        "pdf_figures_complete": pdf_info["has_all_figures"],
        "pdf_tables_complete": pdf_info["has_all_tables"],
        "pdf_ai_declaration": pdf_info["has_ai_declaration"],
        "jitk_page_limit_6_to_8": 6 <= pdf_info["pages"] <= 8,
        "jitk_min_3500_words": pdf_info["words"] >= MIN_PDF_WORDS,
        "jitk_recent_primary_80pct": docx_info["references_2022_plus_pct"] >= 80.0,
    }
    hard = [k for k, v in checks.items() if not v]
    report = {
        "generated": date.today().isoformat(),
        "docx": str(args.docx.relative_to(ROOT)) if args.docx.is_relative_to(ROOT) else str(args.docx),
        "pdf": str(args.pdf.relative_to(ROOT)) if args.pdf.is_relative_to(ROOT) else str(args.pdf),
        "template_sha256": template_hash,
        "docx_info": docx_info,
        "pdf_info": pdf_info,
        "checks": checks,
        "failed_checks": hard,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for key, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {key}")
    print(f"report -> {args.report.relative_to(ROOT) if args.report.is_relative_to(ROOT) else args.report}")
    return 0 if not hard else 1


if __name__ == "__main__":
    raise SystemExit(main())
