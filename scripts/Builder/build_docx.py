#!/usr/bin/env python3
"""Build the AVITEC manuscript DOCX from Markdown and the official template.

The pristine AVITEC template is copied, inspected with lxml, and populated with
python-docx.  Paragraph and table formatting comes from the template's own
style IDs and OOXML prototypes; no second document template is synthesized.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import sys
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph
from lxml import etree

try:
    from avitec_ooxml import NS, W_NS, sha256_file, validate_package
except ModuleNotFoundError:  # Support importlib-based legacy wrappers.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from avitec_ooxml import NS, W_NS, sha256_file, validate_package

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
ART = ROOT / "article"
TEMPLATE = ART / "article.docx"
DRAFT_MD = ART / "drafts" / "article-draft.md"
OUT_DOCX = ART / "drafts" / "article-draft.docx"
OUT_META = ART / "metadata.json"

TOKEN_RE = re.compile(r"(`[^`]+`|\*[^*]+\*)")
DOI_RE = re.compile(r"doi:\s*(10\.\S+?)\.?\s*$")

STYLE_IDS = {
    "article_type": "ArticleType",
    "title": "Title",
    "author": "Author",
    "affiliation": "Affiliation",
    "text": "Text",
    "heading1": "Heading1",
    "heading2": "Heading2",
    "heading3": "Heading3",
    "figure": "Figure",
    "caption": "Caption",
    "table_caption": "Captionfortable",
    "table": "Table",
    "supplementary": "SupplementaryMaterial",
    "reference_head": "ReferenceHead",
    "abstract": "Abstract",
    "keywords": "Keywords",
}


@dataclass
class TemplatePrototypes:
    """OOXML prototypes captured from the pristine AVITEC template."""

    table_properties: etree._Element | None = None
    table_header_ppr: etree._Element | None = None
    table_header_tcpr: etree._Element | None = None
    table_body_first_ppr: etree._Element | None = None
    table_body_first_tcpr: etree._Element | None = None
    table_body_other_ppr: etree._Element | None = None
    table_body_other_tcpr: etree._Element | None = None
    reference_ppr: etree._Element | None = None


def ref_doi(par: str) -> str | None:
    match = DOI_RE.search(par)
    return match.group(1) if match else None


def parse_draft(md_text: str) -> tuple[dict[str, str], list[tuple[str, Any]]]:
    """Parse the manuscript's constrained Markdown dialect into typed blocks."""
    meta: dict[str, str] = {}
    blocks: list[tuple[str, Any]] = []
    lines = md_text.replace("\r\n", "\n").split("\n")
    index = 0
    paragraph_buffer: list[str] = []

    def flush() -> None:
        if paragraph_buffer:
            blocks.append(("para", " ".join(paragraph_buffer).strip()))
            paragraph_buffer.clear()

    while index < len(lines):
        line = lines[index].rstrip()
        if not line.strip():
            flush()
            index += 1
            continue
        if line.startswith("%%"):
            flush()
            body = line[2:]
            handled = False
            for key in ("TYPE", "TITLE", "AUTHOR", "AFFIL", "AUTHORINFO",
                        "HISTORY", "KEYWORDS"):
                if body.startswith(key + ":"):
                    meta[key] = body[len(key) + 1:].strip()
                    handled = True
                    break
            if handled:
                index += 1
                continue
            if body.startswith("ABSTRACT"):
                buffer: list[str] = []
                index += 1
                while (index < len(lines) and lines[index].strip()
                       and not lines[index].startswith(("%%", "#"))):
                    buffer.append(lines[index].strip())
                    index += 1
                meta["ABSTRACT"] = " ".join(buffer)
                continue
            if body.startswith("TCAP|"):
                blocks.append(("tcap", body[5:].strip()))
            elif body.startswith("TNOTE|"):
                blocks.append(("tnote", body[6:].strip()))
            elif body.startswith("FIGURE|"):
                _, path, caption = body.split("|", 2)
                blocks.append(("figure", (path.strip(), caption.strip())))
            elif body.startswith("SUPP|"):
                _, label, text = body.split("|", 2)
                blocks.append(("supp", (label.strip(), text.strip())))
            else:
                raise ValueError(f"unknown marker: {line[:60]}")
            index += 1
            continue
        if line.startswith("### "):
            flush()
            blocks.append(("h3", line[4:].strip()))
        elif line.startswith("## "):
            flush()
            blocks.append(("h2", line[3:].strip()))
        elif line.startswith("# "):
            flush()
            blocks.append(("h1", line[2:].strip()))
        elif line.lstrip().startswith("|"):
            flush()
            rows: list[list[str]] = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells):
                    rows.append(cells)
                index += 1
            blocks.append(("table", rows))
            continue
        elif re.match(r"^\[\d+\]\s", line):
            flush()
            blocks.append(("para", line.strip()))
            index += 1
            continue
        else:
            paragraph_buffer.append(line.strip())
        index += 1
    flush()
    return meta, blocks


def style_by_id(doc, style_id: str):
    """Resolve a template style by its stable OOXML style ID."""
    for style in doc.styles:
        if style.style_id == style_id:
            return style
    raise KeyError(f"template style not found: {style_id}")


def _clear_paragraph_content(paragraph) -> None:
    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)


def _first_run_properties(paragraph) -> etree._Element | None:
    for run in paragraph.runs:
        if run._r.rPr is not None:
            return deepcopy(run._r.rPr)
    return None


def replace_paragraph_text(paragraph, text: str) -> None:
    """Replace visible text while retaining paragraph and first-run formatting."""
    run_properties = _first_run_properties(paragraph)
    _clear_paragraph_content(paragraph)
    run = paragraph.add_run(text)
    if run_properties is not None:
        if run._r.rPr is not None:
            run._r.remove(run._r.rPr)
        run._r.insert(0, run_properties)


def add_runs(paragraph, text: str, size: int | None = None) -> None:
    """Add Markdown-like code and emphasis runs to a paragraph."""
    for token in TOKEN_RE.split(text):
        if not token:
            continue
        if token.startswith("`") and token.endswith("`") and len(token) > 2:
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
            run_fonts = run._r.get_or_add_rPr().get_or_add_rFonts()
            run_fonts.set(qn("w:eastAsia"), "Consolas")
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            run = paragraph.add_run(token[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(token)
        if size is not None:
            run.font.size = Pt(size)


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    return struct.unpack(">II", header[16:24])


def add_figure(doc, path: str, caption: str) -> None:
    absolute_path = Path(path)
    if not absolute_path.is_absolute():
        absolute_path = ROOT / path
    width, height = png_size(absolute_path)
    width_inches = 6.1
    if width_inches * height / width > 6.8:
        width_inches = 6.8 * width / height
    paragraph = doc.add_paragraph(style=style_by_id(doc, STYLE_IDS["figure"]))
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(absolute_path), width=Inches(width_inches))
    caption_paragraph = doc.add_paragraph(style=style_by_id(doc, STYLE_IDS["caption"]))
    add_runs(caption_paragraph, caption)


def _replace_paragraph_properties(paragraph, ppr: etree._Element | None) -> None:
    current = paragraph._p.pPr
    if current is not None:
        paragraph._p.remove(current)
    if ppr is not None:
        paragraph._p.insert(0, deepcopy(ppr))


def _replace_cell_paragraphs(cell, doc, paragraphs: list[dict[str, Any]]) -> None:
    """Replace cell text while retaining the template's paragraph prototypes."""
    prototypes = [
        deepcopy(paragraph._p.pPr) if paragraph._p.pPr is not None else None
        for paragraph in cell.paragraphs
    ]
    for paragraph in list(cell._tc.findall(qn("w:p"))):
        cell._tc.remove(paragraph)
    for index, spec in enumerate(paragraphs):
        paragraph_element = OxmlElement("w:p")
        cell._tc.append(paragraph_element)
        paragraph = Paragraph(paragraph_element, cell)
        prototype = prototypes[index] if index < len(prototypes) else (
            prototypes[0] if prototypes else None
        )
        _replace_paragraph_properties(paragraph, prototype)
        if spec.get("style_id"):
            paragraph.style = style_by_id(doc, spec["style_id"])
        if spec.get("alignment") is not None:
            paragraph.alignment = spec["alignment"]
        for text, bold, italic in spec["runs"]:
            run = paragraph.add_run(text)
            if bold is not None:
                run.bold = bold
            if italic is not None:
                run.italic = italic


def _capture_template_prototypes(doc) -> TemplatePrototypes:
    prototypes = TemplatePrototypes()
    tables = doc.tables
    if len(tables) >= 2:
        sample = tables[1]._tbl
        table_properties = sample.find(qn("w:tblPr"))
        if table_properties is not None:
            prototypes.table_properties = deepcopy(table_properties)
        rows = sample.findall(qn("w:tr"))
        if rows:
            header_cells = rows[0].findall(qn("w:tc"))
            if header_cells:
                header_p = header_cells[0].find(qn("w:p"))
                header_tc = header_cells[0].find(qn("w:tcPr"))
                if header_p is not None and header_p.find(qn("w:pPr")) is not None:
                    prototypes.table_header_ppr = deepcopy(header_p.find(qn("w:pPr")))
                if header_tc is not None:
                    prototypes.table_header_tcpr = deepcopy(header_tc)
        if len(rows) >= 2:
            body_cells = rows[1].findall(qn("w:tc"))
            if body_cells:
                body_p = body_cells[0].find(qn("w:p"))
                body_tc = body_cells[0].find(qn("w:tcPr"))
                if body_p is not None and body_p.find(qn("w:pPr")) is not None:
                    prototypes.table_body_first_ppr = deepcopy(body_p.find(qn("w:pPr")))
                if body_tc is not None:
                    prototypes.table_body_first_tcpr = deepcopy(body_tc)
            if len(body_cells) >= 2:
                other_p = body_cells[1].find(qn("w:p"))
                other_tc = body_cells[1].find(qn("w:tcPr"))
                if other_p is not None and other_p.find(qn("w:pPr")) is not None:
                    prototypes.table_body_other_ppr = deepcopy(other_p.find(qn("w:pPr")))
                if other_tc is not None:
                    prototypes.table_body_other_tcpr = deepcopy(other_tc)

    body = doc.element.body
    for sdt in body.findall(qn("w:sdt")):
        text = "".join(sdt.xpath(".//w:t/text()", namespaces=NS))
        if "Lasmadi" not in text:
            continue
        reference_paragraph = sdt.find(".//" + qn("w:p"))
        if reference_paragraph is not None:
            ppr = reference_paragraph.find(qn("w:pPr"))
            if ppr is not None:
                clone = deepcopy(ppr)
                for div_id in clone.findall(qn("w:divId")):
                    clone.remove(div_id)
                prototypes.reference_ppr = clone
        break
    return prototypes


def _column_widths(rows: list[list[str]], columns: int, total_width: int) -> list[int]:
    maximums = []
    for column in range(columns):
        maximum = max((len(row[column]) if column < len(row) else 0)
                       for row in rows) if rows else 1
        maximums.append(max(8, min(48, maximum)))
    total = sum(maximums)
    widths = [max(700, int(total_width * value / total)) for value in maximums]
    difference = total_width - sum(widths)
    widths[-1] += difference
    return widths


def _replace_cell_properties(cell, tcpr: etree._Element | None,
                             width: int) -> None:
    """Clone a template cell prototype and set the computed column width."""
    current = cell._tc.tcPr
    replacement = deepcopy(tcpr) if tcpr is not None else OxmlElement("w:tcPr")
    for existing in replacement.findall(qn("w:tcW")):
        replacement.remove(existing)
    tcw = OxmlElement("w:tcW")
    tcw.set(qn("w:w"), str(width))
    tcw.set(qn("w:type"), "dxa")
    replacement.insert(0, tcw)
    if current is not None:
        cell._tc.remove(current)
    cell._tc.insert(0, replacement)


def _set_row_flags(row, header: bool = False) -> None:
    trpr = row._tr.get_or_add_trPr()
    if trpr.find(qn("w:cantSplit")) is None:
        trpr.append(OxmlElement("w:cantSplit"))
    if header and trpr.find(qn("w:tblHeader")) is None:
        trpr.append(OxmlElement("w:tblHeader"))


def add_table(doc, caption: str, rows: list[list[str]],
              prototypes: TemplatePrototypes | None = None) -> None:
    """Add an editable table using the AVITEC sample-table prototype."""
    caption_paragraph = doc.add_paragraph(
        style=style_by_id(doc, STYLE_IDS["table_caption"]))
    add_runs(caption_paragraph, caption)

    columns = max((len(row) for row in rows), default=1)
    table = doc.add_table(rows=len(rows), cols=columns)
    current_properties = table._tbl.tblPr
    if prototypes is not None and prototypes.table_properties is not None:
        replacement = deepcopy(prototypes.table_properties)
        width_node = replacement.find(qn("w:tblW"))
        if width_node is not None:
            width_node.set(qn("w:w"), "8930")
            width_node.set(qn("w:type"), "dxa")
        table._tbl.replace(current_properties, replacement)
    else:
        table.style = doc.styles["Table Grid"]

    section = doc.sections[0]
    total_width = (
        section.page_width.twips - section.left_margin.twips - section.right_margin.twips
    )
    widths = _column_widths(rows, columns, total_width)
    grid = table._tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for child in list(grid):
            grid.remove(child)
        for width in widths:
            grid_column = OxmlElement("w:gridCol")
            grid_column.set(qn("w:w"), str(width))
            grid.append(grid_column)

    for row_index, table_row in enumerate(table.rows):
        _set_row_flags(table_row, header=row_index == 0)
        for column_index, cell in enumerate(table_row.cells):
            if row_index == 0:
                ppr = prototypes.table_header_ppr if prototypes else None
                tcpr = prototypes.table_header_tcpr if prototypes else None
            elif column_index == 0:
                ppr = prototypes.table_body_first_ppr if prototypes else None
                tcpr = prototypes.table_body_first_tcpr if prototypes else None
            else:
                ppr = prototypes.table_body_other_ppr if prototypes else None
                tcpr = prototypes.table_body_other_tcpr if prototypes else None
            _replace_cell_properties(cell, tcpr, widths[column_index])
            paragraph = cell.paragraphs[0]
            _clear_paragraph_content(paragraph)
            _replace_paragraph_properties(paragraph, ppr)
            paragraph.style = style_by_id(doc, STYLE_IDS["table"])
            if row_index == 0:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            source_row = rows[row_index]
            text = source_row[column_index] if column_index < len(source_row) else ""
            add_runs(paragraph, text)


def fill_front(doc, meta: dict[str, str], corr_block: str) -> None:
    """Populate the template front matter without replacing its table design."""
    paragraphs = doc.paragraphs
    front_keys = ("TYPE", "TITLE", "AUTHOR", "AFFIL", "AUTHORINFO")
    for index, key in enumerate(front_keys):
        replace_paragraph_text(paragraphs[index], meta.get(key, ""))

    table = doc.tables[0]
    history = meta.get("HISTORY", "")
    history_parts = [part.strip() for part in re.split(r"\s{2,}", history) if part.strip()]
    history_paragraphs: list[dict[str, Any]] = [{
        "runs": [("Article history:", True, False)],
    }]
    history_paragraphs.extend({
        "runs": [(part, False, False)],
    } for part in history_parts)
    _replace_cell_paragraphs(table.cell(1, 0), doc, history_paragraphs)

    _replace_cell_paragraphs(table.cell(1, 2), doc, [{
        "style_id": STYLE_IDS["abstract"],
        "runs": [(meta.get("ABSTRACT", ""), False, False)],
    }])

    _replace_cell_paragraphs(table.cell(2, 0), doc, [
        {"runs": [("Keywords:", True, False)]},
        {
            "style_id": STYLE_IDS["keywords"],
            "runs": [(meta.get("KEYWORDS", ""), False, False)],
        },
    ])

    corr_text = corr_block.strip()
    if corr_text.lower().startswith("corresponding author:"):
        corr_text = corr_text.split(":", 1)[1].strip()
    corr_lines = [line.strip() for line in corr_text.splitlines() if line.strip()]
    corr_paragraphs: list[dict[str, Any]] = [{
        "runs": [("Corresponding Author:", True, False)],
    }]
    corr_paragraphs.extend({
        "runs": [(line, False, False)],
    } for line in corr_lines)
    _replace_cell_paragraphs(table.cell(3, 0), doc, corr_paragraphs)


def fill_running_head(doc, running_head: str) -> None:
    """Replace only the placeholder run; PAGE fields and tabs stay untouched."""
    for section in doc.sections:
        for paragraph in section.header.paragraphs:
            for run in paragraph.runs:
                if "First Author" in run.text:
                    run.text = running_head
                    return


def clear_body(doc) -> None:
    """Keep the AVITEC front matter and remove every sample body element."""
    doc._avitec_prototypes = _capture_template_prototypes(doc)
    body = doc.element.body
    keep = {paragraph._p for paragraph in doc.paragraphs[:6]}
    if doc.tables:
        keep.add(doc.tables[0]._tbl)
    for child in list(body):
        if child.tag in (qn("w:p"), qn("w:tbl"), qn("w:sdt")):
            if child not in keep:
                body.remove(child)


def _add_reference(doc, payload: str,
                   prototypes: TemplatePrototypes | None) -> None:
    paragraph = doc.add_paragraph()
    if prototypes is not None and prototypes.reference_ppr is not None:
        _replace_paragraph_properties(paragraph, prototypes.reference_ppr)
    add_runs(paragraph, payload)


def build_body(doc, meta: dict[str, str],
               blocks: list[tuple[str, Any]]) -> None:
    prototypes: TemplatePrototypes | None = getattr(doc, "_avitec_prototypes", None)
    pending_table_caption: str | None = None
    in_references = False
    for kind, payload in blocks:
        if kind == "h1":
            in_references = payload.strip().upper() == "REFERENCE"
            style_id = (STYLE_IDS["reference_head"] if in_references
                        else STYLE_IDS["heading1"])
            doc.add_paragraph(payload, style=style_by_id(doc, style_id))
        elif kind == "h2":
            doc.add_paragraph(payload, style=style_by_id(doc, STYLE_IDS["heading2"]))
        elif kind == "h3":
            doc.add_paragraph(payload, style=style_by_id(doc, STYLE_IDS["heading3"]))
        elif kind == "para":
            if in_references:
                _add_reference(doc, payload, prototypes)
            else:
                paragraph = doc.add_paragraph(style=style_by_id(doc, STYLE_IDS["text"]))
                add_runs(paragraph, payload)
        elif kind == "figure":
            add_figure(doc, payload[0], payload[1])
        elif kind == "tcap":
            pending_table_caption = payload
        elif kind == "table":
            add_table(doc, pending_table_caption or "", payload, prototypes)
            pending_table_caption = None
        elif kind == "tnote":
            paragraph = doc.add_paragraph(style=style_by_id(doc, STYLE_IDS["text"]))
            add_runs(paragraph, payload)
            for run in paragraph.runs:
                run.italic = True
        elif kind == "supp":
            label, text = payload
            paragraph = doc.add_paragraph(
                style=style_by_id(doc, STYLE_IDS["supplementary"]))
            label_run = paragraph.add_run(label + ": ")
            label_run.bold = True
            add_runs(paragraph, text)


def qa(meta: dict[str, str], blocks: list[tuple[str, Any]]) -> dict[str, Any]:
    body_paragraphs: list[str] = []
    prose_words = 0
    supplementary_words = 0
    in_references = False
    for kind, payload in blocks:
        if kind == "h1":
            in_references = payload.strip().upper() == "REFERENCE"
            continue
        if kind == "para":
            if not in_references:
                body_paragraphs.append(payload)
                prose_words += len(payload.split())
        elif kind == "supp":
            supplementary_words += len(payload[1].split())
        elif kind == "table":
            for row in payload:
                body_paragraphs.append(" ".join(row))
        elif kind == "figure":
            body_paragraphs.append(payload[1])
        elif kind == "tnote":
            body_paragraphs.append(payload)
    body_text = " ".join(body_paragraphs)
    abstract = meta.get("ABSTRACT", "")
    keywords = [keyword.strip() for keyword in meta.get("KEYWORDS", "").split(";")
                if keyword.strip()]

    seen: set[int] = set()
    order_ok = True
    expect = 1
    for match in re.finditer(r"\[(\d+)\]", body_text):
        number = int(match.group(1))
        if number not in seen:
            seen.add(number)
            if number != expect:
                order_ok = False
            expect += 1
    after_punctuation = len(re.findall(r"[.,;]\s*\[\d+\]", body_text))
    dois = [doi for doi in (ref_doi(payload)
                            for kind, payload in blocks if kind == "para") if doi]
    return {
        "abstract_words": len(abstract.split()),
        "keywords": keywords,
        "keywords_in_abstract": [keyword for keyword in keywords
                                 if keyword.lower() in abstract.lower()],
        "body_words": len(body_text.split()),
        "prose_words": prose_words,
        "supplementary_words": supplementary_words,
        "citation_first_order_ok": order_ok,
        "citations_unique": sorted(seen),
        "citations_after_punctuation": after_punctuation,
        "doi_count": len(dois),
        "doi_unique": len(set(dois)),
        "figures": sum(1 for kind, _ in blocks if kind == "figure"),
        "tables": sum(1 for kind, _ in blocks if kind == "table"),
    }


def keep_picture_resolution(doc) -> None:
    """Ask Word not to recompress the embedded raster figures."""
    settings = doc.settings.element
    tag = qn("w:doNotAutoCompressPictures")
    if settings.find(tag) is not None:
        return
    element = settings.makeelement(tag, {})
    later = ("w:forceUpgrade", "w:captions", "w:readModeInkLockDown",
             "w:smartTagType", "w:shapeDefaults", "w:doNotEmbedSmartTags",
             "w:decimalSymbol", "w:listSeparator")
    anchor = None
    for child in settings:
        if child.tag in {qn(name) for name in later}:
            anchor = child
            break
    if anchor is None:
        settings.append(element)
    else:
        anchor.addprevious(element)


def _resolve_art_path(path: Path) -> Path:
    if path.is_absolute():
        return path.resolve()
    return (ART / path).resolve()


def build_document(template: Path, source: Path, output: Path,
                   update_metadata: bool) -> tuple[dict[str, Any], str]:
    """Build one DOCX and return its QA report and template digest."""
    meta, blocks = parse_draft(source.read_text(encoding="utf-8-sig"))
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, output)
    doc = Document(output)
    metadata = json.loads(OUT_META.read_text(encoding="utf-8"))
    author = metadata["authors"]["corresponding"]
    institute = author.get("institute", {})
    address = institute.get("address", {})
    corresponding_name = " ".join(part for part in (
        author.get("first_name"), author.get("middle_name"), author.get("last_name")
    ) if part)
    corresponding_block = (
        f"{corresponding_name}, {institute.get('department', '')}, "
        f"{institute.get('name', '')}, {address.get('city', '')}, "
        f"{address.get('country', '')}. Email: {author.get('email', '')}"
    )
    fill_front(doc, meta, corresponding_block)
    title_short = meta.get("TITLE", "").split(":")[0].strip()
    fill_running_head(doc, f"{author.get('last_name', '')}: {title_short}")
    clear_body(doc)
    build_body(doc, meta, blocks)

    properties = doc.core_properties
    properties.title = meta.get("TITLE", "")
    properties.author = corresponding_name
    properties.subject = meta.get("TYPE", "")
    properties.keywords = meta.get("KEYWORDS", "")
    properties.comments = ""
    properties.category = ""
    keep_picture_resolution(doc)
    doc.save(output)

    package_errors = validate_package(output)
    if package_errors:
        raise RuntimeError("generated DOCX failed package validation:\n- " +
                           "\n- ".join(package_errors))

    report = qa(meta, blocks)
    if update_metadata:
        metadata["document"]["title"]["primary"] = meta.get("TITLE", "")
        metadata["document"]["keywords"] = [
            keyword.strip() for keyword in meta.get("KEYWORDS", "").split(";")
            if keyword.strip()
        ]
        dois = [doi for doi in (ref_doi(payload)
                                for kind, payload in blocks if kind == "para") if doi]
        metadata["document"]["cites"] = dois
        OUT_META.write_text(
            json.dumps(metadata, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        report["metadata_updated"] = True
    else:
        report["metadata_updated"] = False
    return report, sha256_file(template)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DRAFT_MD,
                        help="manuscript Markdown source")
    parser.add_argument("--template", type=Path, default=TEMPLATE,
                        help="pristine AVITEC template")
    parser.add_argument("--output", type=Path, default=OUT_DOCX,
                        help="generated DOCX path")
    metadata_group = parser.add_mutually_exclusive_group()
    metadata_group.add_argument("--update-metadata", action="store_true",
                                help="update article/metadata.json after build")
    metadata_group.add_argument("--no-metadata-update", action="store_true",
                                help="never update article/metadata.json")
    args = parser.parse_args(argv)

    source = _resolve_art_path(args.source)
    template = _resolve_art_path(args.template)
    output = _resolve_art_path(args.output)
    if not source.is_file():
        parser.error(f"manuscript source not found: {source}")
    if not template.is_file():
        parser.error(f"AVITEC template not found: {template}")

    default_metadata_update = output.resolve() == OUT_DOCX.resolve()
    update_metadata = (default_metadata_update and not args.no_metadata_update
                       ) or args.update_metadata
    report, template_digest = build_document(template, source, output, update_metadata)
    print(f"saved: {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output} "
          f"({output.stat().st_size} B)")
    print(f"template: {template_digest}")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if update_metadata:
        print(f"metadata updated: {OUT_META.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
