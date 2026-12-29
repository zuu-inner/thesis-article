#!/usr/bin/env python3
"""Build the JITK (Nusa Mandiri) manuscript DOCX from Markdown and the JITK template.

The pristine template ``article/Template_Jurnal_JITK_Nusa_Mandiri_V12.docx`` is
copied and populated without modifying the original. The builder keeps the
template's journal banner header, accreditation footer, page geometry, and the
two-column body layout. Wide figures and tables are placed inside temporary
single-column sections so they span the full text width while the prose stays
in the template's two-column layout.

Formatting follows the JITK template: Cambria 10 pt body, 14 pt bold title,
centered bold section headings, IEEE references with hanging indent, concise
formula-free captions numbered ``Table N.`` / ``Figure N.`` with a ``Source:``
line, a numbered editable OMML display equation in Cambria Math 14 pt, and the
required closing sections (Declaration of AI Use, Author Contributions,
Funding, Conflict of Interest Statement, Reference).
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
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips

try:
    from build_docx import TOKEN_RE, parse_draft, png_size
    from avitec_ooxml import sha256_file, validate_package
except ModuleNotFoundError:  # Support invocation by file path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_docx import TOKEN_RE, parse_draft, png_size
    from avitec_ooxml import sha256_file, validate_package

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
ART = ROOT / "article"
TEMPLATE = ART / "Template_Jurnal_JITK_Nusa_Mandiri_V12.docx"
DRAFT_MD = ART / "drafts" / "article-jitk.md"
OUT_DOCX = ART / "drafts" / "article-jitk.docx"

FONT = "Cambria"
MATH_FONT = "Cambria Math"
CODE_FONT = "Consolas"
BLACK = RGBColor(0x00, 0x00, 0x00)
SOURCE_LINE = "Source: (Research Results, 2026)"

# JITK requires every formula to be a dedicated Word Equation Editor object
# (Cambria Math 14 pt), never inline math or cropped images. Prose is kept
# formula-free; only the numbered display equation below is built from OMML.
EQUATION_MARKER_PREFIX = "%%EQ|"
EQUATION_EXPRESSION = "S = median(T_V8,i)/median(T_ZE,i), i = 1, ..., 15"
EQUATION_FONT_SIZE_HALF_POINTS = 28  # 14 pt as required by the JITK template
COLUMN_FIGURE_MARKER_PREFIX = "%%FIGCOL|"
COLUMN_FIGURE_WIDTH_IN = 2.95  # fits the template's 3.08 in two-column body

SUPP_SECTIONS = [
    ("Declaration of Generative AI and AI-assisted Technologies", "DECLARATION OF AI USE"),
    ("Author Contributions", "AUTHOR CONTRIBUTIONS"),
    ("Data and Supplementary Materials", "DATA AND SUPPLEMENTARY MATERIALS"),
    ("Funding and Acknowledgment", "FUNDING"),
    ("Conflict of Interest", "CONFLICT OF INTEREST STATEMENT"),
    ("Abbreviations", "ABBREVIATIONS"),
]


# --------------------------------------------------------------------- styling
def style_run(run, size: float = 10, bold: bool = False, italic: bool = False,
              font: str = FONT, superscript: bool = False) -> None:
    run.font.name = font
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font)
    run.font.size = Pt(size)
    if bold:
        run.bold = True
    if italic:
        run.italic = True
    run.font.color.rgb = BLACK
    if superscript:
        run.font.superscript = True


def format_paragraph(paragraph, align=WD_ALIGN_PARAGRAPH.JUSTIFY, *,
                     first_line: int | None = None,
                     left_indent: int | None = None,
                     hanging_indent: int | None = None,
                     space_before: float = 0,
                     space_after: float = 0,
                     keep_with_next: bool = False,
                     single: bool = True) -> None:
    pf = paragraph.paragraph_format
    paragraph.alignment = align
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if single:
        pf.line_spacing = 1.0
    if first_line is not None:
        pf.first_line_indent = Twips(first_line)
    if left_indent is not None:
        pf.left_indent = Twips(left_indent)
    if hanging_indent is not None:
        pf.first_line_indent = Twips(-hanging_indent)
    pf.keep_with_next = keep_with_next


# ----------------------------------------------------------------------- OMML
def _m_r(text: str, size_half_points: int = 28, *, upright: bool = False):
    r = OxmlElement("m:r")
    if upright:
        mrpr = OxmlElement("m:rPr")
        sty = OxmlElement("m:sty")
        sty.set(qn("m:val"), "p")
        mrpr.append(sty)
        r.append(mrpr)
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), MATH_FONT)
    rpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(size_half_points))
    rpr.append(sz)
    szcs = OxmlElement("w:szCs")
    szcs.set(qn("w:val"), str(size_half_points))
    rpr.append(szcs)
    r.append(rpr)
    t = OxmlElement("m:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    return r


def _m_sSub(base: str, sub: str, size_half_points: int = 28):
    ssub = OxmlElement("m:sSub")
    e = OxmlElement("m:e")
    e.append(_m_r(base, size_half_points))
    ssub.append(e)
    sub_elem = OxmlElement("m:sub")
    sub_elem.append(_m_r(sub, size_half_points))
    ssub.append(sub_elem)
    return ssub


def _m_frac(num_children, den_children):
    frac = OxmlElement("m:f")
    num = OxmlElement("m:num")
    for child in num_children:
        num.append(child)
    frac.append(num)
    den = OxmlElement("m:den")
    for child in den_children:
        den.append(child)
    frac.append(den)
    return frac


def normalize_equation(expression: str) -> str:
    return re.sub(r"\s+", " ", expression).strip()


def build_jitk_equation_omml(
        expression: str, size_half_points: int = EQUATION_FONT_SIZE_HALF_POINTS):
    """Build the editable JITK display equation with Cambria Math 14 pt runs."""
    if normalize_equation(expression) != EQUATION_EXPRESSION:
        raise ValueError(f"unsupported JITK equation: {expression!r}")
    omath = OxmlElement("m:oMath")
    omath.append(_m_r("S = ", size_half_points))
    omath.append(_m_frac(
        [_m_r("median(", size_half_points, upright=True),
         _m_sSub("T", "V8,i", size_half_points),
         _m_r(")", size_half_points, upright=True)],
        [_m_r("median(", size_half_points, upright=True),
         _m_sSub("T", "ZE,i", size_half_points),
         _m_r(")", size_half_points, upright=True)],
    ))
    omath.append(_m_r(", i = 1, ..., 15", size_half_points))
    return omath


# -------------------------------------------------------------------- text runs
def _add_plain_segment(paragraph, text: str, size: float, bold: bool,
                       italic: bool) -> None:
    if not text:
        return
    run = paragraph.add_run(text)
    style_run(run, size=size, bold=bold, italic=italic)


def add_rich_text(paragraph, text: str, size: float = 10, bold: bool = False,
                  italic: bool = False, allow_code: bool = True) -> None:
    """Add Markdown-like code/emphasis runs; prose never embeds formulas."""
    for token in TOKEN_RE.split(text):
        if not token:
            continue
        if allow_code and token.startswith("`") and token.endswith("`") and len(token) > 2:
            run = paragraph.add_run(token[1:-1])
            style_run(run, size=max(size - 1, 7.5), bold=bold, italic=False,
                      font=CODE_FONT)
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            _add_plain_segment(paragraph, token[1:-1], size, bold, True)
        else:
            _add_plain_segment(paragraph, token, size, bold, italic)


# ------------------------------------------------------------------- sections
class SectionSpecs:
    def __init__(self, doc):
        paragraphs = doc.paragraphs
        # Paragraph 24 closes the single-column abstract section; paragraph
        # 184 closes the two-column body section in the pristine template.
        # Capture both before any front-matter paragraph is removed.
        self.abstract_break_p = paragraphs[24]._p
        self.sect_single = deepcopy(
            paragraphs[24]._p.find(qn("w:pPr")).find(qn("w:sectPr")))
        self.sect_two = deepcopy(
            paragraphs[184]._p.find(qn("w:pPr")).find(qn("w:sectPr")))

    @staticmethod
    def _as_continuous(sect):
        for existing in sect.findall(qn("w:type")):
            sect.remove(existing)
        type_elem = OxmlElement("w:type")
        type_elem.set(qn("w:val"), "continuous")
        sect.insert(0, type_elem)
        return sect

    def single(self):
        return self._as_continuous(deepcopy(self.sect_single))

    def two(self):
        return self._as_continuous(deepcopy(self.sect_two))


def add_section_break(doc, sect) -> None:
    """End the current section with a minimal paragraph carrying sectPr."""
    paragraph = doc.add_paragraph()
    format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.LEFT, space_before=0,
                     space_after=0, single=False)
    paragraph.paragraph_format.line_spacing = Pt(1)
    ppr = paragraph._p.get_or_add_pPr()
    rpr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "2")
    rpr.append(sz)
    ppr.append(rpr)
    ppr.append(sect)


# ------------------------------------------------------------------- frontend
def set_paragraph_runs(paragraph, parts: list[tuple[str, dict]]) -> None:
    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)
    for text, spec in parts:
        run = paragraph.add_run(text)
        style_run(run, **spec)


def fill_front(doc, meta: dict[str, str], metadata: dict[str, Any]) -> None:
    paragraphs = doc.paragraphs
    author = metadata["authors"]["corresponding"]
    institute = author.get("institute", {})
    address = institute.get("address", {})
    author_name = " ".join(part for part in (
        author.get("first_name"), author.get("middle_name"), author.get("last_name")
    ) if part)
    affil_address = ", ".join(part for part in (
        address.get("city"), address.get("province", {}).get("primary"),
        address.get("country"),
    ) if part)
    affiliation = (
        f"Department of {institute.get('department', 'Informatics Engineering')}, "
        f"{institute.get('name', 'Institut Teknologi PLN')}, "
        f"{', '.join(address.get('streets', []))}, {affil_address}"
    )

    set_paragraph_runs(paragraphs[0], [(meta.get("TITLE", ""), {"size": 14, "bold": True})])
    paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraphs[0].paragraph_format.space_after = Pt(6)

    set_paragraph_runs(paragraphs[2], [
        (author_name, {"size": 10, "bold": True}),
        ("1*", {"size": 10, "bold": True, "superscript": True}),
    ])
    paragraphs[2].alignment = WD_ALIGN_PARAGRAPH.CENTER

    set_paragraph_runs(paragraphs[4], [
        (affiliation, {"size": 10}),
        ("1", {"size": 10, "superscript": True}),
    ])
    paragraphs[4].alignment = WD_ALIGN_PARAGRAPH.CENTER

    set_paragraph_runs(paragraphs[5], [
        ("https://www.itpln.ac.id", {"size": 10}),
        ("1", {"size": 10, "superscript": True}),
    ])
    paragraphs[5].alignment = WD_ALIGN_PARAGRAPH.CENTER

    set_paragraph_runs(paragraphs[6], [
        (author.get("email", ""), {"size": 10}),
        ("1*", {"size": 10, "superscript": True}),
    ])
    paragraphs[6].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Remove the second-institution placeholder lines (P8..P11).
    body = doc.element.body
    for index in range(11, 7, -1):
        element = paragraphs[index]._p
        body.remove(element)

    # Refresh history line (P17 in the pristine template, now shifted up by 4).
    history_paragraph = None
    for paragraph in doc.paragraphs[:24]:
        if paragraph.text.strip().startswith("Submitted:"):
            history_paragraph = paragraph
            break
    if history_paragraph is not None:
        history = meta.get("HISTORY", "").strip()
        if not history:
            timeline = metadata.get("history", {})
            history = (
                f"Submitted: {timeline.get('submitted', '[pending]')}, "
                f"Revised: {timeline.get('revised', '[pending]')}, "
                f"Accepted: {timeline.get('accepted', '[pending]')}, "
                f"Published: {timeline.get('published', '[pending]')}."
            )
        elif not history.endswith("."):
            history += "."
        set_paragraph_runs(history_paragraph, [(history, {"size": 9})])
        history_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Abstract paragraph: bold italic label + italic body.
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("Abstract—") or paragraph.text.strip().startswith("Abstract\u2014"):
            for child in list(paragraph._p):
                if child.tag != qn("w:pPr"):
                    paragraph._p.remove(child)
            label = paragraph.add_run("Abstract— ")
            style_run(label, size=10, bold=True, italic=True)
            body_run = paragraph.add_run(meta.get("ABSTRACT", ""))
            style_run(body_run, size=10, italic=True)
            format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY,
                             space_before=3, space_after=3)
            break

    keywords = ", ".join(
        keyword.strip() for keyword in meta.get("KEYWORDS", "").split(";")
        if keyword.strip()
    )
    for paragraph in doc.paragraphs:
        stripped = paragraph.text.strip()
        if stripped.startswith("Keywords:") or stripped.startswith("Keywords :"):
            set_paragraph_runs(paragraph, [
                ("Keywords: ", {"size": 10, "bold": True, "italic": True}),
                (keywords + ".", {"size": 10, "italic": True}),
            ])
            format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY,
                             space_before=0, space_after=3)
            break


def prepare_body(doc, specs: SectionSpecs) -> None:
    """Drop the template sample body and keep only the abstract break.

    The template's trailing body sectPr is replaced with the two-column
    section properties so that all generated prose flows in two columns.
    """
    body = doc.element.body
    children = list(body)
    abstract_index = children.index(specs.abstract_break_p)
    for child in children[abstract_index + 1:]:
        body.remove(child)
    # Replace the template's trailing section properties with the body layout.
    for existing in body.findall(qn("w:sectPr")):
        body.remove(existing)
    body.append(specs.two())


# ------------------------------------------------------------------- headings
def add_heading(doc, text: str, level: int = 1) -> None:
    paragraph = doc.add_paragraph()
    if level == 1:
        format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.CENTER,
                         space_before=6, space_after=4, keep_with_next=True)
        run = paragraph.add_run(text.upper())
        style_run(run, size=10, bold=True)
    elif level == 2:
        format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.LEFT,
                         space_before=5, space_after=2, keep_with_next=True)
        run = paragraph.add_run(text)
        style_run(run, size=10, bold=True)
    else:
        format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.LEFT,
                         space_before=4, space_after=2, keep_with_next=True)
        run = paragraph.add_run(text)
        style_run(run, size=10, bold=True, italic=True)


def add_body_paragraph(doc, text: str) -> None:
    paragraph = doc.add_paragraph()
    align = WD_ALIGN_PARAGRAPH.LEFT if "http" in text else WD_ALIGN_PARAGRAPH.JUSTIFY
    format_paragraph(paragraph, align, first_line=567)
    add_rich_text(paragraph, text, size=10)


def add_equation_block(doc, expression: str, number: int) -> None:
    """Add a numbered display equation matching the JITK template pattern."""
    paragraph = doc.add_paragraph()
    format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY,
                     space_before=2, space_after=2)
    paragraph.paragraph_format.tab_stops.add_tab_stop(
        Twips(4320), WD_TAB_ALIGNMENT.RIGHT)
    paragraph._p.append(build_jitk_equation_omml(
        expression, EQUATION_FONT_SIZE_HALF_POINTS))
    number_run = paragraph.add_run()
    number_run.add_tab()
    number_run.add_text(f"({number})")
    style_run(number_run, size=10)


def add_reference_paragraph(doc, text: str) -> None:
    paragraph = doc.add_paragraph()
    format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY, left_indent=540,
                     hanging_indent=540)
    text = re.sub(r"^\[(\d+)\]\s+", r"[\1]\t", text)
    add_rich_text(paragraph, text, size=10)


# -------------------------------------------------------------------- figures
def add_figure_block(doc, specs: SectionSpecs, path: str, caption: str,
                     wrap: bool = True, column: bool = False) -> None:
    if wrap:
        add_section_break(doc, specs.two())
    absolute_path = Path(path)
    if not absolute_path.is_absolute():
        absolute_path = ROOT / path
    width, height = png_size(absolute_path)
    if column:
        width_inches = COLUMN_FIGURE_WIDTH_IN
    else:
        width_inches = 6.0
        if width_inches * height / width > 7.2:
            width_inches = 7.2 * width / height
    image_paragraph = doc.add_paragraph()
    format_paragraph(image_paragraph, WD_ALIGN_PARAGRAPH.CENTER,
                     space_before=2 if column else 4,
                     space_after=1 if column else 2, keep_with_next=True)
    image_paragraph.add_run().add_picture(str(absolute_path), width=Inches(width_inches))
    source_paragraph = doc.add_paragraph()
    format_paragraph(source_paragraph, WD_ALIGN_PARAGRAPH.LEFT,
                     space_before=0, space_after=0, keep_with_next=True)
    source_run = source_paragraph.add_run(SOURCE_LINE)
    style_run(source_run, size=9)
    caption_paragraph = doc.add_paragraph()
    format_paragraph(caption_paragraph, WD_ALIGN_PARAGRAPH.CENTER,
                     space_before=0, space_after=2 if column else 4)
    add_rich_text(caption_paragraph, caption, size=9)
    if wrap:
        add_section_break(doc, specs.single())


# --------------------------------------------------------------------- tables
def column_widths(rows: list[list[str]], columns: int, total_twips: int) -> list[int]:
    """Allocate table columns using the longest unbreakable token per column.

    Character-count-only allocation gave narrow columns such as "Phase" or
    "server-lanjut" less width than a single word needs, causing ugly
    mid-word wrapping (for example "Phas e" and "serve r"). Each column's
    weight combines its longest token with a capped total length.
    """
    weights = []
    for column in range(columns):
        cells = [row[column] if column < len(row) else "" for row in rows]
        longest_token = max((len(token) for cell in cells for token in cell.split()), default=1)
        longest_cell = max((len(cell) for cell in cells), default=1)
        weights.append(max(6, longest_token + 2, min(26, longest_cell)))
    total = sum(weights) or 1
    widths = [max(620, int(total_twips * weight / total)) for weight in weights]
    # Enforce minimum width needed for the longest token (~95 twips per char
    # at 8 pt plus cell padding), redistributing from the widest columns.
    for column in range(columns):
        needed = max(
            len(token) * 95 + 220
            for row in rows
            for token in (row[column] if column < len(row) else "Phase").split()
        ) if rows else 700
        if widths[column] < needed:
            deficit = needed - widths[column]
            donor = max(range(columns), key=lambda c: widths[c])
            if donor != column and widths[donor] - deficit > 620:
                widths[donor] -= deficit
                widths[column] += deficit
    difference = total_twips - sum(widths)
    widths[-1] += difference
    return widths


def set_cell_borders(cell) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    borders = tcpr.find(qn("w:tcBorders"))
    if borders is not None:
        tcpr.remove(borders)
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")
        borders.append(element)
    tcpr.append(borders)


def add_table_block(doc, specs: SectionSpecs, caption: str,
                    rows: list[list[str]], note: str | None = None,
                    wrap: bool = True) -> None:
    if wrap:
        add_section_break(doc, specs.two())
    caption_paragraph = doc.add_paragraph()
    format_paragraph(caption_paragraph, WD_ALIGN_PARAGRAPH.CENTER,
                     space_before=4, space_after=2, keep_with_next=True)
    add_rich_text(caption_paragraph, caption, size=9)

    columns = max((len(row) for row in rows), default=1)
    table = doc.add_table(rows=len(rows), cols=columns)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl = table._tbl
    tblpr = tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblpr.append(layout)
    total_width = 9071
    tblw = tblpr.find(qn("w:tblW"))
    if tblw is None:
        tblw = OxmlElement("w:tblW")
        tblpr.append(tblw)
    tblw.set(qn("w:w"), str(total_width))
    tblw.set(qn("w:type"), "dxa")

    widths = column_widths(rows, columns, total_width)
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for child in list(grid):
            grid.remove(child)
        for width in widths:
            col = OxmlElement("w:gridCol")
            col.set(qn("w:w"), str(width))
            grid.append(col)

    for row_index, table_row in enumerate(table.rows):
        trpr = table_row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        if row_index == 0:
            trpr.append(OxmlElement("w:tblHeader"))
        for col_index, cell in enumerate(table_row.cells):
            set_cell_borders(cell)
            tcpr = cell._tc.get_or_add_tcPr()
            tcw = tcpr.find(qn("w:tcW"))
            if tcw is None:
                tcw = OxmlElement("w:tcW")
                tcpr.insert(0, tcw)
            tcw.set(qn("w:w"), str(widths[col_index]))
            tcw.set(qn("w:type"), "dxa")
            valign = OxmlElement("w:vAlign")
            valign.set(qn("w:val"), "center")
            tcpr.append(valign)
            paragraph = cell.paragraphs[0]
            text = rows[row_index][col_index] if col_index < len(rows[row_index]) else ""
            align = (WD_ALIGN_PARAGRAPH.CENTER
                     if row_index == 0 or len(text) <= 24
                     else WD_ALIGN_PARAGRAPH.LEFT)
            format_paragraph(paragraph, align, space_before=0, space_after=0)
            add_rich_text(paragraph, text, size=8, bold=(row_index == 0))

    source_paragraph = doc.add_paragraph()
    format_paragraph(source_paragraph, WD_ALIGN_PARAGRAPH.LEFT,
                     space_before=2, space_after=0)
    run = source_paragraph.add_run(SOURCE_LINE)
    style_run(run, size=9)

    if note:
        note_paragraph = doc.add_paragraph()
        format_paragraph(note_paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY,
                         space_before=2, space_after=0)
        add_rich_text(note_paragraph, note, size=9, italic=True)

    if wrap:
        add_section_break(doc, specs.single())


# --------------------------------------------------------------------- body
def parse_jitk_draft(md_text: str) -> tuple[dict[str, str], list[tuple[str, Any]]]:
    """Parse the shared draft dialect and lift ``%%EQ|``/``%%FIGCOL|`` lines."""
    equations: list[str] = []
    column_figures: list[tuple[str, str]] = []
    rewritten: list[str] = []
    for line in md_text.replace("\r\n", "\n").split("\n"):
        if line.startswith(EQUATION_MARKER_PREFIX):
            marker = f"@@JITK_EQUATION_{len(equations)}@@"
            equations.append(line[len(EQUATION_MARKER_PREFIX):].strip())
            rewritten.extend(["", marker, ""])
        elif line.startswith(COLUMN_FIGURE_MARKER_PREFIX):
            marker = f"@@JITK_FIGCOL_{len(column_figures)}@@"
            _, path, caption = line.split("|", 2)
            column_figures.append((path.strip(), caption.strip()))
            rewritten.extend(["", marker, ""])
        else:
            rewritten.append(line)
    meta, raw_blocks = parse_draft("\n".join(rewritten))
    blocks: list[tuple[str, Any]] = []
    resolved = 0
    resolved_figures = 0
    for kind, payload in raw_blocks:
        if kind == "para":
            text = payload.strip()
            match = re.fullmatch(r"@@JITK_EQUATION_(\d+)@@", text)
            if match:
                blocks.append(("equation", equations[int(match.group(1))]))
                resolved += 1
                continue
            match = re.fullmatch(r"@@JITK_FIGCOL_(\d+)@@", text)
            if match:
                blocks.append(("figcol", column_figures[int(match.group(1))]))
                resolved_figures += 1
                continue
        blocks.append((kind, payload))
    if resolved != len(equations):
        raise ValueError(
            f"unresolved JITK equation markers: {len(equations) - resolved}")
    if resolved_figures != len(column_figures):
        raise ValueError(
            f"unresolved JITK column-figure markers: "
            f"{len(column_figures) - resolved_figures}")
    return meta, blocks


def build_body(doc, specs: SectionSpecs, blocks: list[tuple[str, Any]]) -> None:
    supps: dict[str, str] = {}
    in_post = False
    equation_number = 0
    index = 0
    while index < len(blocks):
        kind, payload = blocks[index]
        index += 1

        if kind == "supp":
            label, text = payload
            supps[label.strip()] = text.strip()
            continue

        if kind == "equation":
            equation_number += 1
            add_equation_block(doc, payload, equation_number)
            continue

        if kind == "h1":
            title = payload.strip()
            if title.upper() == "REFERENCE":
                add_closing_sections(doc, supps)
                add_heading(doc, "REFERENCE", 1)
                for ref_kind, ref_payload in blocks[index:]:
                    if ref_kind == "para":
                        add_reference_paragraph(doc, ref_payload)
                return
            if title.upper() == "CONCLUSION":
                in_post = True
            add_heading(doc, title, 1)
            continue

        if in_post and kind in ("para", "tnote"):
            if kind == "para":
                add_body_paragraph(doc, payload)
            else:
                paragraph = doc.add_paragraph()
                format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY)
                add_rich_text(paragraph, payload, size=9, italic=True)
            continue

        if kind == "h2":
            add_heading(doc, payload, 2)
        elif kind == "h3":
            add_heading(doc, payload, 3)
        elif kind == "para":
            add_body_paragraph(doc, payload)
        elif kind == "figcol":
            add_figure_block(doc, specs, payload[0], payload[1],
                             wrap=False, column=True)
        elif kind in ("figure", "tcap", "table", "tnote"):
            # Group adjacent wide blocks into one single-column section so
            # consecutive figures/tables do not each force a column-balancing
            # break that leaves half-empty columns.
            end = index - 1
            while end < len(blocks) and blocks[end][0] in ("figure", "tcap", "table", "tnote"):
                end += 1
            group = blocks[index - 1:end]
            has_graphics = any(k in ("figure", "table") for k, _ in group)
            if has_graphics:
                add_section_break(doc, specs.two())
            pending_caption: str | None = None
            j = 0
            while j < len(group):
                gk, gp = group[j]
                j += 1
                if gk == "figure":
                    add_figure_block(doc, specs, gp[0], gp[1], wrap=False)
                elif gk == "tcap":
                    pending_caption = gp
                elif gk == "table":
                    note: str | None = None
                    if j < len(group) and group[j][0] == "tnote":
                        note = group[j][1]
                        j += 1
                    add_table_block(doc, specs, pending_caption or "", gp, note, wrap=False)
                    pending_caption = None
                elif gk == "tnote":
                    paragraph = doc.add_paragraph()
                    format_paragraph(paragraph, WD_ALIGN_PARAGRAPH.JUSTIFY)
                    add_rich_text(paragraph, gp, size=9, italic=True)
            if has_graphics:
                add_section_break(doc, specs.single())
            index = end
        else:  # pragma: no cover
            raise ValueError(f"unexpected block: {kind}")


def add_closing_sections(doc, supps: dict[str, str]) -> None:
    for label, heading in SUPP_SECTIONS:
        if label not in supps:
            continue
        add_heading(doc, heading, 1)
        add_body_paragraph(doc, supps[label])


# ------------------------------------------------------------------- qa/main
def dedupe_para_ids(path: Path) -> None:
    """Repair duplicate ``w14:paraId`` values in the template's footer parts.

    The pristine JITK template contains repeated paragraph IDs inside
    ``footer1.xml`` and ``footer2.xml``, which violates OOXML uniqueness.
    The generated copy is repaired without touching the template file.
    """
    import zipfile
    from lxml import etree

    W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
    with zipfile.ZipFile(path) as archive:
        entries = [(info, archive.read(info.filename)) for info in archive.infolist()]
    used: set[str] = set()
    counter = 0x10000000
    repaired = 0
    new_entries: list[tuple[zipfile.ZipInfo, bytes]] = []
    for info, data in entries:
        if not info.filename.endswith(".xml"):
            new_entries.append((info, data))
            continue
        root = etree.fromstring(data)
        changed = False
        for element in root.iter():
            para_id = element.get(f"{{{W14_NS}}}paraId")
            if not para_id:
                continue
            if para_id in used:
                while f"{counter:08X}" in used:
                    counter += 1
                new_id = f"{counter:08X}"
                counter += 1
                element.set(f"{{{W14_NS}}}paraId", new_id)
                para_id = new_id
                changed = True
                repaired += 1
            used.add(para_id)
        if changed:
            data = etree.tostring(root, xml_declaration=True, encoding="UTF-8",
                                  standalone=True)
        new_entries.append((info, data))
    if repaired:
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for info, data in new_entries:
                archive.writestr(info, data)


def build_document(template: Path, source: Path, output: Path) -> dict[str, Any]:
    meta, blocks = parse_jitk_draft(source.read_text(encoding="utf-8-sig"))
    metadata = json.loads((ART / "metadata.json").read_text(encoding="utf-8"))
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, output)
    doc = Document(output)
    specs = SectionSpecs(doc)
    fill_front(doc, meta, metadata)
    prepare_body(doc, specs)
    build_body(doc, specs, blocks)

    author = metadata["authors"]["corresponding"]
    corresponding_name = " ".join(part for part in (
        author.get("first_name"), author.get("middle_name"), author.get("last_name")
    ) if part)
    properties = doc.core_properties
    properties.title = meta.get("TITLE", "")
    properties.author = corresponding_name
    properties.subject = "Original Research Article (JITK)"
    properties.keywords = meta.get("KEYWORDS", "")
    properties.comments = ""
    properties.category = ""
    doc.save(output)
    dedupe_para_ids(output)

    package_errors = validate_package(output)
    if package_errors:
        raise RuntimeError("generated DOCX failed package validation:\n- " +
                           "\n- ".join(package_errors))
    return {
        "title_words": len(meta.get("TITLE", "").split()),
        "abstract_words": len(meta.get("ABSTRACT", "").split()),
        "figures": sum(1 for kind, _ in blocks if kind in ("figure", "figcol")),
        "tables": sum(1 for kind, _ in blocks if kind == "table"),
        "equations": sum(1 for kind, _ in blocks if kind == "equation"),
        "sections_2col": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DRAFT_MD)
    parser.add_argument("--template", type=Path, default=TEMPLATE)
    parser.add_argument("--output", type=Path, default=OUT_DOCX)
    args = parser.parse_args(argv)

    source = args.source if args.source.is_absolute() else (ART / args.source).resolve()
    template = args.template if args.template.is_absolute() else (ART / args.template).resolve()
    output = args.output if args.output.is_absolute() else (ART / args.output).resolve()
    if not source.is_file():
        parser.error(f"manuscript source not found: {source}")
    if not template.is_file():
        parser.error(f"JITK template not found: {template}")

    report = build_document(template, source, output)
    print(f"saved: {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output} "
          f"({output.stat().st_size} B)")
    print(f"template: {sha256_file(template)}")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
