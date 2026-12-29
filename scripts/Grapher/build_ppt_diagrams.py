#!/usr/bin/env python3
"""Build editable PowerPoint sources for Figures 1 and 2.

Per supervisor guidance (2026-12-23), diagrams are authored as PowerPoint slides
and exported to PNG at 300 dpi via PowerPoint rather than screen-captured.
Run this script to write the .pptx sources under ``diagram_src/``; then run
``export_ppt_diagrams.ps1`` to produce the 300-dpi PNGs consumed by the builder.
"""
from __future__ import annotations

import os
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC_DIR = ROOT / "article" / "scripts" / "Grapher" / "diagram_src"

NAVY = RGBColor(0x1F, 0x38, 0x64)
GOLD = RGBColor(0xC9, 0x97, 0x00)
INK = RGBColor(0x1F, 0x1F, 0x1F)
MUTED = RGBColor(0x4A, 0x55, 0x68)
CARD = RGBColor(0xF7, 0xF9, 0xFC)
BORDER = RGBColor(0x9D, 0xB2, 0xD1)
PILL_BASE = RGBColor(0xEC, 0xF1, 0xF7)
PILL_ZE = RGBColor(0xFF, 0xF4, 0xD6)
PILL_ZE_BORDER = RGBColor(0xC9, 0x97, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"


def _no_line(shape):
    shape.line.fill.background()


def rounded_box(slide, x, y, w, h, fill, line, radius=0.06):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.adjustments[0] = radius
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        _no_line(shp)
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1.0)
    shp.shadow.inherit = False
    return shp


def style_text_frame(tf, anchor=MSO_ANCHOR.MIDDLE):
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor


def add_text(slide, x, y, w, h, paragraphs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, margins=True):
    """paragraphs: list of dict(text, size, bold, color, italic?, space_after?)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    style_text_frame(tf, anchor)
    if not margins:
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    for i, spec in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = spec.get("align", align)
        if i > 0:
            p.space_before = Pt(spec.get("space_before", 2))
        p.space_after = Pt(spec.get("space_after", 0))
        run = p.add_run()
        run.text = spec["text"]
        run.font.name = FONT
        run.font.size = Pt(spec.get("size", 10))
        run.font.bold = spec.get("bold", False)
        run.font.italic = spec.get("italic", False)
        run.font.color.rgb = spec.get("color", INK)
    return tb


def add_header(slide, title, subtitle, width):
    rounded_box(slide, 0.14, 0.12, width - 0.28, 0.54, NAVY, None, radius=0.12)
    add_text(
        slide, 0.26, 0.15, width - 0.52, 0.48,
        [
            {"text": title, "size": 12.5, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space_after": 0},
            {"text": subtitle, "size": 7.8, "color": RGBColor(0xDD, 0xE6, 0xF4), "align": PP_ALIGN.CENTER, "space_before": 0},
        ],
        anchor=MSO_ANCHOR.MIDDLE,
    )


def figure1(path: Path):
    W, H = 6.4, 3.6
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    add_header(
        slide,
        "Three execution boundaries, one paired comparison",
        "Baseline: V8 JSON.parse (eager)   |   Treatment: ZE, C++23 on-demand parser via 64-bit WebAssembly",
        W,
    )

    cards = [
        (0.14, 1.96, "In-process access", "A–C", [
            ("A", "Full materialization", "parse the whole document"),
            ("B", "Partial projection", "materialize a partial shape"),
            ("C", "Selective traversal", "read nested fields lazily"),
        ]),
        (2.22, 1.96, "Repository layer", "D", [
            ("", "Warmed Mongo cache", "canonical bytes, lazy count"),
            ("", "File-store path", "read and count elements"),
        ]),
        (4.30, 1.96, "HTTP endpoint", "E", [
            ("", "GET /rekap", "middleware, four repository reads"),
            ("", "Template render", "complete server response"),
        ]),
    ]

    top = 0.84
    card_h = 2.02
    for x, w, title, badge, rows in cards:
        rounded_box(slide, x, top, w, card_h, CARD, BORDER, radius=0.06)
        # header strip
        add_text(slide, x + 0.08, top + 0.05, w - 0.66, 0.30,
                 [{"text": title, "size": 9.6, "bold": True, "color": NAVY}], anchor=MSO_ANCHOR.MIDDLE)
        # badge
        bx = x + w - 0.54
        rounded_box(slide, bx, top + 0.08, 0.46, 0.24, GOLD, None, radius=0.35)
        add_text(slide, bx, top + 0.08, 0.46, 0.24,
                 [{"text": badge, "size": 7.6, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER}],
                 anchor=MSO_ANCHOR.MIDDLE, margins=False)

        ry = top + 0.42
        for key, heading, detail in rows:
            row_h = 0.47 if len(rows) == 3 else 0.63
            if key:
                rounded_box(slide, x + 0.10, ry + 0.04, 0.28, 0.28, NAVY, None, radius=0.30)
                add_text(slide, x + 0.10, ry + 0.04, 0.28, 0.28,
                         [{"text": key, "size": 9.5, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER}],
                         anchor=MSO_ANCHOR.MIDDLE, margins=False)
                tx = x + 0.44
            else:
                tx = x + 0.14
            add_text(slide, tx, ry - 0.01, w - (tx - x) - 0.08, row_h,
                     [
                         {"text": heading, "size": 9.4, "bold": True, "color": INK, "space_after": 0},
                         {"text": detail, "size": 7.9, "color": MUTED, "space_before": 1},
                     ], anchor=MSO_ANCHOR.MIDDLE)
            ry += row_h

    # Bottom comparison pills
    py = 3.05
    rounded_box(slide, 0.14, py, 2.96, 0.42, PILL_BASE, BORDER, radius=0.30)
    add_text(slide, 0.22, py, 2.80, 0.42,
             [{"text": "Baseline: V8 JSON.parse (eager)", "size": 9.6, "bold": True, "color": NAVY, "align": PP_ALIGN.CENTER}],
             anchor=MSO_ANCHOR.MIDDLE, margins=False)
    rounded_box(slide, 3.30, py, 2.96, 0.42, PILL_ZE, PILL_ZE_BORDER, radius=0.30)
    add_text(slide, 3.38, py, 2.80, 0.42,
             [{"text": "Treatment: ZE (C++23 on-demand, wasm64)", "size": 9.6, "bold": True, "color": INK, "align": PP_ALIGN.CENTER}],
             anchor=MSO_ANCHOR.MIDDLE, margins=False)

    prs.save(path)


def figure2(path: Path):
    W, H = 4.8, 6.4
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    add_header(
        slide,
        "Measurement and provenance protocol",
        "Two environments (dev device, SAQ server) · paired rounds · archived evidence",
        W,
    )

    steps = [
        ("1  Warmup", "3 untimed warmups per engine path before measurement"),
        ("2  15 paired measurement rounds", "Path order rotated every round; phase E alternates engines (10 requests each)"),
        ("3  Parity gate (phase E)", "300 response bodies must be byte-identical; a mismatch voids the run"),
        ("4  Raw exhibit and record", "Schema validator rejects incomplete records; valid records enter analysis"),
        ("5  Paired bootstrap inference", "B = 10,000 resamples; 95% CI on S = T_V8/T_ZE; evidence ledger with SHA-256 provenance"),
    ]

    x = 0.32
    w = W - 0.64
    y = 0.84
    h = 0.88
    gap = 0.25
    for idx, (head, detail) in enumerate(steps):
        fill = PILL_ZE if idx == 4 else CARD
        border = PILL_ZE_BORDER if idx == 4 else BORDER
        rounded_box(slide, x, y, w, h, fill, border, radius=0.07)
        add_text(
            slide, x + 0.12, y + 0.08, w - 0.24, h - 0.16,
            [
                {"text": head, "size": 10.4, "bold": True, "color": NAVY, "space_after": 1},
                {"text": detail, "size": 8.8, "color": INK},
            ],
            anchor=MSO_ANCHOR.MIDDLE,
        )
        if idx < len(steps) - 1:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.DOWN_ARROW, Inches(W / 2 - 0.10), Inches(y + h + 0.045),
                Inches(0.20), Inches(0.16),
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = NAVY
            arrow.line.fill.background()
            arrow.shadow.inherit = False
        y += h + gap

    prs.save(path)


def main() -> int:
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    figure1(SRC_DIR / "fig1-boundaries.pptx")
    figure2(SRC_DIR / "fig2-measurement-protocol.pptx")
    print(f"wrote {SRC_DIR / 'fig1-boundaries.pptx'}")
    print(f"wrote {SRC_DIR / 'fig2-measurement-protocol.pptx'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
