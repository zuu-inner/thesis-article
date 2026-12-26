#!/usr/bin/env python3
"""Build the thinking-flow presentation for the 23 Dec 2026 supervision.

Output: ``article/presentation/ze-thinking-flow.pptx`` (16:9, 10 slides).
The deck follows the supervisor's example structure (Fakta -> Tantangan Utama
-> Motivasi -> Existing Studies -> Research Gap) and then presents the ZE
proposal, evaluation design, results per boundary, and contribution.

All figures come from the manuscript tables and the validated measurement
records; no raster screenshots are used.
"""
from __future__ import annotations

import os
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
OUT = ROOT / "article" / "presentation" / "ze-thinking-flow.pptx"

FONT = "Segoe UI"
NAVY = RGBColor(0x15, 0x2C, 0x4E)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
STEEL = RGBColor(0x2E, 0x5E, 0x8C)
YELLOW = RGBColor(0xF4, 0xB4, 0x1A)
YELLOW_SOFT = RGBColor(0xFF, 0xF4, 0xD1)
BG = RGBColor(0xF3, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1B, 0x24, 0x33)
GRAY = RGBColor(0x5B, 0x67, 0x7A)
LINE = RGBColor(0xD8, 0xDF, 0xEA)
GREEN = RGBColor(0x1B, 0x7A, 0x54)
GREEN_SOFT = RGBColor(0xE6, 0xF4, 0xEC)
RED = RGBColor(0xB3, 0x35, 0x2B)
RED_SOFT = RGBColor(0xFB, 0xEB, 0xE9)
AMBER = RGBColor(0x9A, 0x67, 0x00)

W = 13.333
H = 7.5
SLIDE_COUNT = 10


def rgb_fill(shape, color: RGBColor) -> None:
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.shadow.inherit = False


def rect(slide, x, y, w, h, fill=WHITE, line=None, radius=None,
         line_width=1.0, shape_type=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    rgb_fill(shp, fill)
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_width)
    if radius is not None and shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    return shp


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    return tb, tf


def style_run(run, size, color=INK, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def write(tf, paragraphs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
          line_spacing=1.05, space_after=5):
    """Fill a text frame.

    ``paragraphs`` is a list of items: a string, or a tuple
    ``(text, {size, color, bold, italic, space_before, space_after, bullet})``
    or a list of ``(text, spec)`` runs.
    """
    first = True
    for item in paragraphs:
        paragraph = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        paragraph.alignment = align
        paragraph.line_spacing = line_spacing
        paragraph.space_after = Pt(space_after)
        runs = item if isinstance(item, list) else [item]
        for run_item in runs:
            if isinstance(run_item, tuple):
                text, spec = run_item
            else:
                text, spec = run_item, {}
            if spec.get("bullet"):
                text = "\u2022  " + text
            run = paragraph.add_run()
            run.text = text
            style_run(run, spec.get("size", size), spec.get("color", color),
                      spec.get("bold", bold), spec.get("italic", False))
            paragraph.space_before = Pt(spec.get("space_before", 0))
            if "space_after" in spec:
                paragraph.space_after = Pt(spec["space_after"])
    return tf


def base_slide(prs, title, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    rect(slide, 0, 0, W, 1.08, NAVY)
    rect(slide, 0, 1.08, W, 0.075, YELLOW)
    tb, tf = textbox(slide, 0.55, 0.16, 12.0, 0.8, MSO_ANCHOR.MIDDLE)
    write(tf, [(title, {"size": 29, "bold": True, "color": WHITE})], line_spacing=1.0)
    # slide number pill and short footer
    rect(slide, 12.35, 6.98, 0.55, 0.34, NAVY, radius=0.18,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 12.35, 6.98, 0.55, 0.34, MSO_ANCHOR.MIDDLE)
    write(tf, [(str(number), {"size": 11, "bold": True, "color": WHITE})],
          align=PP_ALIGN.CENTER, space_after=0)
    tb, tf = textbox(slide, 0.55, 6.99, 10.5, 0.3, MSO_ANCHOR.MIDDLE)
    write(tf, [("Alur berpikir penelitian  |  ZE: on-demand JSON parsing di server Node.js",
                {"size": 9.5, "color": GRAY})], space_after=0)
    return slide


def badge(slide, x, y, w, h, label, fill=YELLOW, color=NAVY, size=12):
    rect(slide, x, y, w, h, fill, radius=0.28, shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, x, y, w, h, MSO_ANCHOR.MIDDLE)
    write(tf, [(label, {"size": size, "bold": True, "color": color})],
          align=PP_ALIGN.CENTER, space_after=0)


def card(slide, x, y, w, h, title=None, body=None, *, accent=YELLOW,
         fill=WHITE, border=LINE, title_size=19, body_size=15,
         title_color=NAVY, body_color=GRAY, badge_label=None):
    rect(slide, x, y, w, h, fill, line=border, radius=0.06,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.1)
    rect(slide, x, y, 0.085, h, accent)
    pad_left = 0.28
    if badge_label is not None:
        badge(slide, x + 0.26, y + 0.22, 0.42, 0.42, badge_label, accent, NAVY, 13)
        title_x = x + 0.8
    else:
        title_x = x + pad_left
    top = y + 0.2
    if title:
        tb, tf = textbox(slide, title_x, top, w - (title_x - x) - 0.2, 0.5)
        write(tf, [(title, {"size": title_size, "bold": True, "color": title_color})],
              line_spacing=1.0, space_after=0)
        top += 0.52
    if body:
        tb, tf = textbox(slide, x + pad_left, top, w - pad_left - 0.2, h - (top - y) - 0.14)
        write(tf, body, size=body_size, color=body_color, line_spacing=1.06,
              space_after=6)


def build() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # ------------------------------------------------------------------ 1 title
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = NAVY
    rect(slide, 0, 0, 0.22, H, YELLOW)
    rect(slide, 0.9, 1.05, 2.9, 0.42, YELLOW, radius=0.3,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.9, 1.05, 2.9, 0.42, MSO_ANCHOR.MIDDLE)
    write(tf, [("ALUR BERPIKIR PENELITIAN", {"size": 11.5, "bold": True, "color": NAVY})],
          align=PP_ALIGN.CENTER, space_after=0)
    tb, tf = textbox(slide, 0.9, 1.75, 11.6, 1.9)
    write(tf, [("On-Demand JSON Parsing in Node.js Servers via WebAssembly: A Multi-Boundary Evaluation",
                {"size": 34, "bold": True, "color": WHITE})], line_spacing=1.02, space_after=0)
    rect(slide, 0.95, 3.78, 1.6, 0.06, YELLOW)
    tb, tf = textbox(slide, 0.9, 4.05, 11.1, 1.45)
    write(tf, [
        ("Dari fakta ke kontribusi: di batas mana parser on-demand unggul?", 
         {"size": 20, "color": YELLOW, "bold": True, "space_after": 14}),
        ("Rafi Indra Pramudhito Zuhayr", {"size": 17, "color": WHITE, "bold": True,
                                          "space_after": 3}),
        ("Program Studi Teknik Informatika, Institut Teknologi PLN, Jakarta",
         {"size": 13, "color": RGBColor(0xC9, 0xD5, 0xE6)}),
    ])
    tb, tf = textbox(slide, 0.9, 6.65, 8.0, 0.35)
    write(tf, [("Presentasi bimbingan  |  23 Desember 2026", {"size": 11, "color": RGBColor(0x9F, 0xB2, 0xCC)})],
          space_after=0)

    # ------------------------------------------------------------------ 2 Fakta
    slide = base_slide(prs, "Fakta", 2)
    cards = [
        ("JSON parsing ada di jalur kritis",
         [("Server Node.js banyak menyimpan state sebagai JSON: setiap request membaca, memvalidasi, "
           "dan mengubah payload sebelum field pertama dipakai.", {})]),
        ("JSON.parse = materialisasi penuh",
         [("V8 JSON.parse memeriksa seluruh dokumen dan membentuk seluruh objek di memori sebelum "
           "aplikasi bisa menyentuh field pertama.", {})]),
        ("Biaya eager materialization",
         [("Aplikasi sering hanya membaca sebagian kecil field. Mematerialisasi seluruh dokumen "
           "membayar biaya parsing untuk data yang tidak pernah dibaca.", {})]),
        ("Parser on-demand sudah ada",
         [("simdjson, On-demand JSON, Mison, Sparser, JSONSki, dan FAD.js menunjukkan bahwa membaca "
           "langsung dari byte mentah bisa menghindari pekerjaan yang tidak perlu [2,3,4,5,6,9].", {})]),
    ]
    for idx, (title, body) in enumerate(cards):
        cx = 0.55 + (idx % 2) * 6.2
        cy = 1.48 + (idx // 2) * 2.62
        card(slide, cx, cy, 5.95, 2.34, title, body, title_size=19, body_size=14.5,
             body_color=INK, badge_label=str(idx + 1))

    # ------------------------------------------------------------------ 3 Tantangan
    slide = base_slide(prs, "Tantangan Utama", 3)
    rect(slide, 0.55, 1.44, 12.23, 1.62, NAVY, radius=0.08,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    badge(slide, 0.86, 1.72, 0.9, 0.38, "RQ1", YELLOW, NAVY, 14)
    tb, tf = textbox(slide, 1.95, 1.55, 10.55, 1.42, MSO_ANCHOR.MIDDLE)
    write(tf, [
        ("Apakah keunggulan parser on-demand bertahan saat melewati batas repository "
         "dan endpoint HTTP di server Node.js nyata?", {"size": 22, "bold": True, "color": WHITE})
    ], line_spacing=1.06, space_after=0)

    boundaries = [
        ("A–C", "Akses in-process",
         ["Phase A  full materialization", "Phase B  partial projection",
          "Phase C  selective traversal"],
         "Membandingkan V8 JSON.parse dan ZE pada dokumen korpus yang sama."),
        ("D", "Lapisan repository",
         ["Warmed Mongo canonical-bytes", "File-store path"],
         "Menyentuh state store saq-report: read() vs readCount()."),
        ("E", "Endpoint HTTP",
         ["GET /rekap", "Middleware, routing, 4 repository reads, render"],
         "Uji apakah keunggulan bertahan sampai respons HTTP penuh."),
    ]
    for idx, (b, title, bullets, note) in enumerate(boundaries):
        cx = 0.55 + idx * 4.16
        rect(slide, cx, 3.28, 3.9, 3.55, WHITE, line=LINE, radius=0.06,
             shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.1)
        rect(slide, cx, 3.28, 3.9, 0.1, YELLOW)
        badge(slide, cx + 0.24, 3.53, 0.72, 0.4, b, YELLOW, NAVY, 14)
        tb, tf = textbox(slide, cx + 1.08, 3.48, 2.65, 0.52, MSO_ANCHOR.MIDDLE)
        write(tf, [(title, {"size": 18, "bold": True, "color": NAVY})], space_after=0)
        tb, tf = textbox(slide, cx + 0.24, 4.16, 3.46, 1.85)
        write(tf, [(line, {"size": 14, "color": INK, "bullet": True, "space_after": 7})
                   for line in bullets], line_spacing=1.03, space_after=6)
        tb, tf = textbox(slide, cx + 0.24, 6.05, 3.46, 0.66)
        write(tf, [(note, {"size": 12.5, "color": GRAY, "italic": True})], line_spacing=1.0, space_after=0)

    # ------------------------------------------------------------------ 4 Motivasi
    slide = base_slide(prs, "Motivasi", 4)
    card(slide, 0.55, 1.5, 5.95, 4.5, "Mengapa ZE?",
         [("Parser on-demand yang bisa dipakai langsung di Node.js:", {"bold": True, "color": NAVY, "size": 16}),
          ("antarmuka on-demand membaca langsung dari byte mentah dan hanya mematerialisasi region yang diakses [2]",
           {"bullet": True, "size": 15}),
          ("parser C++23 dengan lookup table hasil generate untuk number parsing dan validasi UTF-8 [21,22]",
           {"bullet": True, "size": 15}),
          ("dikemas sebagai modul 64-bit WebAssembly dengan binding C-ABI minimal ke Node.js, tanpa modifikasi engine",
           {"bullet": True, "size": 15}),
          ("tanpa STL di core, arena dan slot pool statis untuk state parser", {"bullet": True, "size": 15})],
         title_size=22, body_size=15, body_color=INK)
    card(slide, 6.83, 1.5, 5.95, 4.5, "Mengapa lintas batas?",
         [("Kecepatan parsing di mikrobenchmark tidak otomatis bertahan saat masuk ke aplikasi nyata:",
           {"bold": True, "color": NAVY, "size": 16}),
          ("lapisan repository boleh mengubah bytes, cache, atau menghitung ulang setiap request",
           {"bullet": True, "size": 15}),
          ("endpoint HTTP menambah middleware, routing, render template, dan serialisasi",
           {"bullet": True, "size": 15}),
          ("diperlukan satu estiman dan bukti per batas untuk mengetahui di mana ZE menang, setara, atau kalah",
           {"bullet": True, "size": 15})],
         title_size=22, body_size=15, body_color=INK, accent=BLUE)
    rect(slide, 0.55, 6.22, 12.23, 0.62, YELLOW_SOFT, line=YELLOW, radius=0.25,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.75, 6.22, 11.9, 0.62, MSO_ANCHOR.MIDDLE)
    write(tf, [("Satu pertanyaan riset, lima fase pengukuran, dua lingkungan: dev device dan SAQ server.",
                {"size": 15.5, "bold": True, "color": NAVY})], align=PP_ALIGN.CENTER, space_after=0)

    # ------------------------------------------------------------------ 5 Existing Studies
    slide = base_slide(prs, "Existing Studies", 5)
    groups = [
        ("Baseline eager", "V8 JSON.parse / JSON.stringify pada aplikasi yang sama",
         "Dipilih karena merupakan jalur default server Node.js dan ditulis dalam C++ di dalam engine."),
        ("On-demand dan selective parsing", "simdjson [3]  •  On-demand JSON [2]  •  Mison [4]  •  Sparser [5]  •  JSONSki [6]  •  FAD.js [9]",
         "Menunjukkan parsing atau akses selektif dapat menghindari pembacaan seluruh dokumen."),
        ("Primitif parsing berkecepatan tinggi", "Number parsing [21]  •  Validasi UTF-8 [22]  •  URL/DNS [23,24]  •  SIMD Unicode [25,26]",
         "Menjadi dasar scalar/lookup-table dan vektor instruksi pada parser modern."),
        ("WebAssembly dan binding lintas bahasa", "Runtime dan overhead WebAssembly [30,31,33]  •  Penggunaan di Node.js [32]  •  Pertukaran data [35,36,37]",
         "Menjelaskan biaya dan peluang memanggil kode native dari JavaScript."),
    ]
    for idx, (title, items, note) in enumerate(groups):
        cx = 0.55 + (idx % 2) * 6.2
        cy = 1.48 + (idx // 2) * 2.62
        rect(slide, cx, cy, 5.95, 2.36, WHITE, line=LINE, radius=0.06,
             shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.1)
        rect(slide, cx, cy, 0.085, 2.36, YELLOW if idx % 2 == 0 else BLUE)
        tb, tf = textbox(slide, cx + 0.28, cy + 0.18, 5.45, 0.45)
        write(tf, [(title, {"size": 18.5, "bold": True, "color": NAVY})], space_after=0)
        tb, tf = textbox(slide, cx + 0.28, cy + 0.72, 5.45, 0.82)
        write(tf, [(items, {"size": 14.5, "bold": True, "color": INK})], line_spacing=1.05, space_after=0)
        tb, tf = textbox(slide, cx + 0.28, cy + 1.58, 5.45, 0.66)
        write(tf, [(note, {"size": 12.5, "color": GRAY, "italic": True})], line_spacing=1.03, space_after=0)

    # ------------------------------------------------------------------ 6 Research Gap
    slide = base_slide(prs, "Research Gap", 6)
    card(slide, 0.55, 1.5, 5.95, 3.45, "Sudah diukur",
         [("eval on-demand umumnya berada pada satu batas:", {"bold": True, "color": NAVY, "size": 15}),
          ("isolasi in-process, loop parsing, atau microbenchmark", {"bullet": True, "size": 14.5}),
          ("perbandingan parser pada dokumen sintetis atau task analitik", {"bullet": True, "size": 14.5}),
          ("pengukuran WebAssembly pada runtime/container, jarang pada batas aplikasi Node.js nyata",
           {"bullet": True, "size": 14.5})],
         title_size=21, body_size=14.5, body_color=INK, accent=BLUE)
    card(slide, 6.83, 1.5, 5.95, 3.45, "Belum diukur",
         [("belum ada bukti lintas batas untuk ZE pada workload state-store Node.js:", {"bold": True, "color": NAVY, "size": 15}),
          ("akses in-process A–C", {"bullet": True, "size": 14.5}),
          ("lapisan repository D: file store vs warmed canonical bytes", {"bullet": True, "size": 14.5}),
          ("endpoint HTTP E: GET /rekap dengan parity gate byte-identik", {"bullet": True, "size": 14.5})],
         title_size=21, body_size=14.5, body_color=INK, accent=YELLOW, fill=YELLOW_SOFT)
    rect(slide, 0.55, 5.25, 12.23, 1.6, NAVY, radius=0.08,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.95, 5.25, 11.5, 1.6, MSO_ANCHOR.MIDDLE)
    write(tf, [
        [("Gap:  ", {"size": 19, "bold": True, "color": YELLOW}),
         ("belum ada evaluasi lintas batas yang menunjukkan di mana parser on-demand ZE "
          "unggul, setara dengan, atau kalah dari V8 JSON.parse pada server Node.js nyata.",
          {"size": 19, "bold": True, "color": WHITE})]
    ], line_spacing=1.08, space_after=0)

    # ------------------------------------------------------------------ 7 Usulan ZE
    slide = base_slide(prs, "Usulan: ZE (kombinasi + evaluasi)", 7)
    comps = [
        ("1", "Antarmuka on-demand",
         "DOM-like walk membaca langsung dari byte mentah; hanya region yang diakses yang dipahami dan dimaterialisasi [2]."),
        ("2", "Parser C++23",
         "Header-first, tanpa STL di core, arena + slot pool statis; lookup table hasil generate untuk number parsing dan UTF-8 validation [21,22]."),
        ("3", "Binding wasm64 C-ABI",
         "Kompilasi 64-bit WebAssembly, kontrak C-ABI minimal, dipanggil dari Node.js melalui binding tanpa modifikasi V8."),
    ]
    for idx, (num, title, body) in enumerate(comps):
        cx = 0.55 + idx * 4.16
        rect(slide, cx, 1.5, 3.9, 2.9, WHITE, line=LINE, radius=0.06,
             shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.1)
        rect(slide, cx, 1.5, 3.9, 0.1, YELLOW)
        badge(slide, cx + 0.24, 1.76, 0.5, 0.42, num, NAVY, WHITE, 16)
        tb, tf = textbox(slide, cx + 0.86, 1.72, 2.95, 0.5, MSO_ANCHOR.MIDDLE)
        write(tf, [(title, {"size": 16.5, "bold": True, "color": NAVY})], space_after=0)
        tb, tf = textbox(slide, cx + 0.24, 2.38, 3.45, 1.85)
        write(tf, [(body, {"size": 14.2, "color": INK})], line_spacing=1.08, space_after=0)
    rect(slide, 0.55, 4.65, 12.23, 1.12, YELLOW_SOFT, line=YELLOW, radius=0.1,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.85, 4.65, 11.7, 1.12, MSO_ANCHOR.MIDDLE)
    write(tf, [
        [("Kontribusi pada kombinasi, bukan algoritma baru:  ", {"size": 16.5, "bold": True, "color": NAVY}),
         ("ZE menggabungkan antarmuka on-demand, parser C++23 dengan lookup table, dan binding wasm64 "
          "menjadi parser Node.js yang dapat dipakai; lalu dievaluasi terhadap V8 JSON.parse di aplikasi yang sama.",
          {"size": 15.5, "color": INK})]
    ], line_spacing=1.06, space_after=0)
    rect(slide, 0.55, 6.0, 12.23, 0.78, WHITE, line=LINE, radius=0.12,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.85, 6.0, 11.7, 0.78, MSO_ANCHOR.MIDDLE)
    write(tf, [
        [("Baseline:  ", {"size": 15, "bold": True, "color": NAVY}),
         ("V8 JSON.parse + JSON.stringify pada saq-report yang sama  •  ", {"size": 14.5, "color": INK}),
         ("Treatment:  ", {"size": 15, "bold": True, "color": NAVY}),
         ("ze_json (ZE) via wasm64  •  output wajib byte-identik pada parity gate fase E",
          {"size": 14.5, "color": INK})]
    ], space_after=0)

    # ------------------------------------------------------------------ 8 Desain Evaluasi
    slide = base_slide(prs, "Desain Evaluasi", 8)
    # Left: phases
    rect(slide, 0.55, 1.45, 6.05, 5.45, WHITE, line=LINE, radius=0.05,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.1)
    rect(slide, 0.55, 1.45, 6.05, 0.09, YELLOW)
    tb, tf = textbox(slide, 0.85, 1.68, 5.5, 0.45)
    write(tf, [("Lima fase dalam tiga batas eksekusi", {"size": 20, "bold": True, "color": NAVY})], space_after=0)
    rows = [
        ("A", "In-process", "Full materialization — parse seluruh dokumen"),
        ("B", "In-process", "Partial projection — proyeksi bentuk parsial"),
        ("C", "In-process", "Selective traversal — akses mendalam field bersarang"),
        ("D", "Repository", "Warmed Mongo canonical bytes vs file store"),
        ("E", "HTTP endpoint", "GET /rekap — server penuh, parity gate 300 respons"),
    ]
    for idx, (letter, boundary, desc) in enumerate(rows):
        ry = 2.26 + idx * 0.82
        rect(slide, 0.85, ry, 5.45, 0.68, BG, radius=0.12,
             shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
        badge(slide, 0.98, ry + 0.13, 0.44, 0.42, letter, NAVY, WHITE, 14)
        tb, tf = textbox(slide, 1.54, ry + 0.06, 4.65, 0.58, MSO_ANCHOR.MIDDLE)
        write(tf, [[(boundary + "  —  ", {"size": 13.5, "bold": True, "color": NAVY}),
                    (desc, {"size": 12.8, "color": INK})]], space_after=0)
    tb, tf = textbox(slide, 0.85, 6.34, 5.5, 0.45)
    write(tf, [("Dua lingkungan: dev device dan SAQ server (Node 26.13.1 / V8 14.6, 15 round berpasangan per sel).",
                {"size": 11.5, "color": GRAY, "italic": True})], line_spacing=1.0, space_after=0)

    # Right: protocol steps
    rect(slide, 6.83, 1.45, 5.95, 5.45, WHITE, line=LINE, radius=0.05,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.1)
    rect(slide, 6.83, 1.45, 5.95, 0.09, BLUE)
    tb, tf = textbox(slide, 7.12, 1.68, 5.4, 0.45)
    write(tf, [("Protokol pengukuran dan inferensi", {"size": 20, "bold": True, "color": NAVY})], space_after=0)
    steps = [
        ("1", "Warmup", "3 putaran untimed untuk memanaskan jalur kode dan cache."),
        ("2", "15 paired rounds", "Rotasi urutan V8/ZE tiap putaran; waktu per round dicatat byte-identik."),
        ("3", "Parity gate (fase E)", "Output kedua mesin harus identik byte untuk 300 respons."),
        ("4", "Estiman S = T_V8 / T_ZE", "Rasio median level-round (bukan median rasio 15 putaran)."),
        ("5", "95% paired bootstrap", "Resampling bersama 15 pasangan round, B = 10.000, replikasi dari exhibit mentah."),
    ]
    for idx, (num, title, desc) in enumerate(steps):
        sy = 2.24 + idx * 0.79
        rect(slide, 7.12, sy, 5.38, 0.66, BG if idx % 2 == 0 else WHITE, line=LINE,
             radius=0.12, shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
        badge(slide, 7.24, sy + 0.12, 0.42, 0.42, num, YELLOW, NAVY, 13)
        tb, tf = textbox(slide, 7.78, sy + 0.04, 4.65, 0.58, MSO_ANCHOR.MIDDLE)
        write(tf, [[(title + "  ", {"size": 13.2, "bold": True, "color": NAVY}),
                    (desc, {"size": 11.8, "color": INK})]], line_spacing=1.0, space_after=0)
    tb, tf = textbox(slide, 7.12, 6.28, 5.4, 0.5)
    write(tf, [("Seluruh angka dihitung ulang dari raw exhibit dan record tervalidasi (SHA-256 provenance).",
                {"size": 11.5, "color": GRAY, "italic": True})], line_spacing=1.0, space_after=0)

    # ------------------------------------------------------------------ 9 Hasil per Batas
    slide = base_slide(prs, "Hasil per Batas", 9)
    results = [
        ("A", "Full materialization", "V8 lebih cepat 15–23×", "S = 0.04–0.07", "Red", RED, RED_SOFT),
        ("B", "Partial projection", "V8 lebih cepat 6–13×", "S = 0.08–0.16", "Red", RED, RED_SOFT),
        ("C", "Selective traversal", "Bergantung payload", "S = 0.05–1.65", "Amber", AMBER, YELLOW_SOFT),
        ("D", "Repository (warmed)", "ZE unggul 2.88× (dev) dan 2.67× (server); file store ≈ 1.0 tanpa keunggulan",
         "2.88 [2.57, 3.05]  •  2.67 [2.51, 2.86]", "Green", GREEN, GREEN_SOFT),
        ("E", "HTTP endpoint", "GET /rekap: tidak terbedakan di dev device; modest di server",
         "dev 1.05 / 1.03  •  server 1.15 [1.08, 1.18]", "Green-blue", BLUE, RGBColor(0xE8, 0xF0, 0xF8)),
    ]
    for idx, (letter, boundary, finding, numbers, _tag, accent, soft) in enumerate(results):
        ry = 1.45 + idx * 1.04
        rect(slide, 0.55, ry, 12.23, 0.92, soft, line=LINE, radius=0.1,
             shape_type=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.9)
        rect(slide, 0.55, ry, 0.1, 0.92, accent)
        badge(slide, 0.82, ry + 0.22, 0.48, 0.48, letter, accent, WHITE, 17)
        tb, tf = textbox(slide, 1.46, ry + 0.06, 2.75, 0.8, MSO_ANCHOR.MIDDLE)
        write(tf, [(boundary, {"size": 16, "bold": True, "color": NAVY})], line_spacing=1.0, space_after=0)
        tb, tf = textbox(slide, 4.25, ry + 0.06, 4.0, 0.8, MSO_ANCHOR.MIDDLE)
        write(tf, [(finding, {"size": 13.2, "color": INK})], line_spacing=1.03, space_after=0)
        tb, tf = textbox(slide, 8.3, ry + 0.06, 4.3, 0.8, MSO_ANCHOR.MIDDLE)
        write(tf, [(numbers, {"size": 13.0, "bold": True, "color": NAVY})], align=PP_ALIGN.RIGHT, line_spacing=1.03, space_after=0)
    tb, tf = textbox(slide, 0.55, 6.72, 11.5, 0.3)
    write(tf, [("Sumber: naskah artikel, Tabel 3–7 dan Figure 5–6; speedup S > 1 berarti ZE lebih cepat dari V8 JSON.parse.",
                {"size": 11.5, "color": GRAY, "italic": True})], space_after=0)

    # ------------------------------------------------------------------ 10 Kontribusi
    slide = base_slide(prs, "Kontribusi dan Interpretasi", 10)
    card(slide, 0.55, 1.45, 5.95, 2.72, "Kontribusi",
         [("bukti multi-boundary: menang (warmed canonical bytes), setara (endpoint dev), atau kalah (full materialization)",
           {"bullet": True, "size": 13.4, "space_after": 4}),
          ("protokol terkunci: estiman level-round S, 15 putaran berpasangan, paired bootstrap 95%",
           {"bullet": True, "size": 13.4, "space_after": 4}),
          ("pipeline checksum: manifest korpus, raw exhibit, record tervalidasi, evidence ledger",
           {"bullet": True, "size": 13.4})],
         title_size=20, body_size=13.4, body_color=INK, accent=YELLOW)
    card(slide, 6.83, 1.45, 5.95, 2.72, "Interpretasi",
         [("ZE unggul bila desain store menghindari re-parsing (canonical bytes) dan saat akses selektif hanya menyentuh sedikit field dokumen besar",
           {"bullet": True, "size": 13.4, "space_after": 4}),
          ("kalah pada full materialization dan partial projection; keunggulan endpoint tipis dan hanya di server",
           {"bullet": True, "size": 13.4, "space_after": 4}),
          ("bukan pemenang universal: pilih berdasarkan batas eksekusi dan pola akses",
           {"bullet": True, "size": 13.4})],
         title_size=20, body_size=13.4, body_color=INK, accent=BLUE)
    rect(slide, 0.55, 4.35, 12.23, 1.2, WHITE, line=LINE, radius=0.08,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.82, 4.45, 11.7, 0.35)
    write(tf, [("Batasan yang harus dibaca bersama hasil", {"size": 15.5, "bold": True, "color": NAVY})], space_after=0)
    tb, tf = textbox(slide, 0.82, 4.82, 11.75, 0.66)
    write(tf, [("latensi wall-clock saja (bukan memori, CPU time, atau energi)  •  dua site: dev device dan SAQ server  •  "
                "treatment wasm64, bukan comparator native in-process  •  fase D warm-cache steady-state, bukan cold path",
                {"size": 12.8, "color": INK})], line_spacing=1.05, space_after=0)
    rect(slide, 0.55, 5.78, 12.23, 0.95, NAVY, radius=0.1,
         shape_type=MSO_SHAPE.ROUNDED_RECTANGLE)
    tb, tf = textbox(slide, 0.85, 5.78, 11.7, 0.95, MSO_ANCHOR.MIDDLE)
    write(tf, [[("Takeaway:  ", {"size": 18, "bold": True, "color": YELLOW}),
                ("keunggulan parser on-demand ditentukan oleh batas eksekusi dan desain akses, bukan hanya kecepatan parsing.",
                 {"size": 18, "bold": True, "color": WHITE})]], line_spacing=1.04, space_after=0)

    return prs


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs = build()
    prs.core_properties.title = "Alur berpikir penelitian: On-Demand JSON Parsing in Node.js Servers via WebAssembly"
    prs.core_properties.author = "Rafi Indra Pramudhito Zuhayr"
    prs.core_properties.subject = "Presentasi bimbingan skripsi 23 Desember 2026"
    prs.save(OUT)
    print(f"saved: {OUT.relative_to(ROOT)} ({OUT.stat().st_size} B, {len(prs.slides)} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
