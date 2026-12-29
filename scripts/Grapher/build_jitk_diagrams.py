#!/usr/bin/env python3
"""Generate the compact JITK protocol and inference diagrams.

The AVITEC archive keeps its full-size PowerPoint-authored figures.  The JITK
variant needs column-width, formula-free versions of AVITEC Figures 2 and 3 so
that the two-column manuscript carries the same measurement-flowchart content
without exceeding the eight-page limit.

This script writes deterministic SVG masters to ``drafts/charts/jitk/`` and
rasterizes them with headless Chromium at 6x scale.  The AVITEC diagrams under
``scripts/Grapher/diagram/`` and ``assets/images/`` are not touched.

Usage:
    python scripts/Grapher/build_jitk_diagrams.py
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ.get("THESIS_WORKSPACE_ROOT", Path(__file__).resolve().parents[3])).resolve()
OUT_DIR = ROOT / "article" / "drafts" / "charts" / "jitk"

FONT = "Arial, Helvetica, sans-serif"
NAVY = "#1F3864"
GOLD = "#C99700"
INK = "#1F1F1F"
MUTED = "#4A5568"
CARD = "#F7F9FC"
BORDER = "#9DB2D1"
PILL_ZE = "#FFF4D6"
WHITE = "#FFFFFF"
SUBTLE = "#DDE6F4"


def _text(x, y, value, size, *, fill=INK, weight="normal", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">'
        f"{value}</text>"
    )


def _header(width, title, subtitle):
    return "\n".join([
        f'<rect x="6" y="4" width="{width - 12}" height="30" rx="6" fill="{NAVY}"/>',
        _text(width / 2, 17, title, 11.0, fill=WHITE, weight="bold", anchor="middle"),
        _text(width / 2, 27.5, subtitle, 7.6, fill=SUBTLE, anchor="middle"),
    ])


def _box(x, y, w, h, *, fill=CARD, border=BORDER, radius=5):
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'rx="{radius}" fill="{fill}" stroke="{border}" stroke-width="1"/>'
    )


def _arrow_down(x, y0, y1, *, color=NAVY):
    # Shaft ends just before the arrowhead tip at y1.
    tip = y1
    base = y1 - 3.8
    return "\n".join([
        f'<line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{base:.1f}" '
        f'stroke="{color}" stroke-width="1.5"/>',
        f'<polygon points="{x:.1f},{tip:.1f} {x - 2.6:.1f},{base:.1f} '
        f'{x + 2.6:.1f},{base:.1f}" fill="{color}"/>',
    ])


def _solo_box(x, y, w, h, label, *, fill=CARD, border=BORDER, bold=False):
    weight = "bold" if bold else "normal"
    color = NAVY if bold else INK
    size = 9.0 if bold else 8.8
    return "\n".join([
        _box(x, y, w, h, fill=fill, border=border),
        _text(x + w / 2, y + h / 2 + size * 0.35, label, size,
              fill=color, weight=weight, anchor="middle"),
    ])


def figure2_svg() -> str:
    """Compact measurement-and-provenance protocol (AVITEC Figure 2)."""
    W, H = 300, 250
    steps = [
        ("1  Warmup", "3 untimed warmups per engine path before measurement"),
        ("2  15 paired measurement rounds", "Path order rotated each round; phase E alternates engines"),
        ("3  Parity gate (phase E)", "300 response bodies must match exactly; mismatch voids run"),
        ("4  Raw exhibit and record", "Schema validation rejects incomplete records"),
        ("5  Paired bootstrap inference", "10,000 resamples, 95% interval, SHA-256 ledger"),
    ]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{WHITE}"/>',
        _header(W, "Measurement and provenance protocol",
                "Two sites · 15 paired rounds · archived evidence"),
    ]
    x, w, h, gap = 16, W - 32, 34, 8
    y = 40
    for index, (heading, detail) in enumerate(steps):
        fill = PILL_ZE if index == len(steps) - 1 else CARD
        border = GOLD if index == len(steps) - 1 else BORDER
        out.append(_box(x, y, w, h, fill=fill, border=border))
        out.append(_text(x + 9, y + 13.5, heading, 9.6, fill=NAVY, weight="bold"))
        out.append(_text(x + 9, y + 26.5, detail, 8.2))
        if index < len(steps) - 1:
            out.append(_arrow_down(W / 2, y + h, y + h + gap))
        y += h + gap
    out.append("</svg>")
    return "\n".join(out) + "\n"


def figure3_svg() -> str:
    """Compact inference-and-claim procedure (AVITEC Figure 3)."""
    W, H = 300, 266
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{WHITE}"/>',
        _header(W, "Inference and claim protocol",
                "One cell · 15 paired rounds · no pooling"),
    ]
    x, w = 18, W - 36
    out.append(_solo_box(x, 40, w, 24, "One cell: 15 paired rounds"))
    out.append(_arrow_down(W / 2, 64, 71))
    out.append(_solo_box(x, 71, w, 26, "Compute ratio of medians (V8 baseline)"))
    out.append(_arrow_down(W / 2, 97, 104))
    out.append(_solo_box(x, 104, w, 27,
                         "Paired bootstrap: 10,000 resamples, 95% interval"))
    out.append(_arrow_down(W / 2, 131, 138))
    out.append(_box(x, 138, w, 28, fill=PILL_ZE, border=GOLD))
    out.append(_text(W / 2, 155, "Where does the 95% interval lie relative to 1?",
                     8.8, fill=INK, weight="normal", anchor="middle"))

    branch_w = 89.3
    branch_xs = [6, (W - branch_w) / 2, W - 6 - branch_w]
    # Branch bus from the decision box to the three outcome boxes.
    bus_y = 172
    top = 180
    out.append(f'<line x1="{W / 2}" y1="166" x2="{W / 2}" y2="{bus_y}" '
               f'stroke="{NAVY}" stroke-width="1.4"/>')
    out.append(f'<line x1="{branch_xs[0] + branch_w / 2:.1f}" y1="{bus_y}" '
               f'x2="{branch_xs[2] + branch_w / 2:.1f}" y2="{bus_y}" '
               f'stroke="{NAVY}" stroke-width="1.4"/>')
    for bx in branch_xs:
        out.append(_arrow_down(bx + branch_w / 2, bus_y, top))

    branches = [
        ("Above 1", ["ZE faster at this", "boundary"], NAVY, "#ECF1F7", BORDER),
        ("Below 1", ["V8 faster at this", "boundary"], INK, "#ECF1F7", BORDER),
        ("Includes 1", ["Not distinguishable", "at this precision"], GOLD, PILL_ZE, GOLD),
    ]
    bh = 42
    for bx, (heading, lines, hcolor, fill, border) in zip(branch_xs, branches):
        out.append(_box(bx, top, branch_w, bh, fill=fill, border=border))
        out.append(_text(bx + branch_w / 2, top + 12.5, heading, 8.7,
                         fill=hcolor, weight="bold", anchor="middle"))
        for line_idx, line in enumerate(lines):
            out.append(_text(bx + branch_w / 2, top + 24.5 + line_idx * 9.8,
                             line, 7.8, fill=INK, anchor="middle"))

    # Converge all outcome boxes into the one-claim record step.
    converge_y = 228
    for bx in branch_xs:
        out.append(f'<line x1="{bx + branch_w / 2:.1f}" y1="{top + bh}" '
                   f'x2="{bx + branch_w / 2:.1f}" y2="{converge_y}" '
                   f'stroke="{NAVY}" stroke-width="1.4"/>')
    out.append(f'<line x1="{branch_xs[0] + branch_w / 2:.1f}" y1="{converge_y}" '
               f'x2="{branch_xs[2] + branch_w / 2:.1f}" y2="{converge_y}" '
               f'stroke="{NAVY}" stroke-width="1.4"/>')
    out.append(_arrow_down(W / 2, converge_y, 235))
    out.append(_box(x, 235, w, 24, fill=NAVY, border=NAVY))
    out.append(_text(W / 2, 251, "Record one claim per cell; no pooling", 9.0,
                     fill=WHITE, weight="bold", anchor="middle"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _find_browser(explicit: str | None = None) -> str:
    candidates = [
        explicit,
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        shutil.which("msedge"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(candidate)
    raise SystemExit("No Chromium browser found; pass --browser <path>.")


def _rasterize(browser: str, svg: Path, width: int, height: int,
               scale: int, out_png: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / out_png.name
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--default-background-color=FFFFFFFF",
                f"--force-device-scale-factor={scale}",
                f"--window-size={width},{height}",
                f"--screenshot={staged}",
                svg.resolve().as_uri(),
            ],
            check=True,
            capture_output=True,
        )
        shutil.copyfile(staged, out_png)
        digest = hashlib.sha256(out_png.read_bytes()).hexdigest()
        print(f"wrote {out_png.relative_to(ROOT)} "
              f"({width * scale}x{height * scale} px, sha256 {digest[:16]})")


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default=None)
    parser.add_argument("--scale", type=int, default=6,
                        help="device scale factor for PNG export (default: 6)")
    args = parser.parse_args(argv)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    browser = _find_browser(args.browser)
    targets = [
        ("fig2-measurement-protocol", figure2_svg(), 300, 250),
        ("fig3-decision-flow", figure3_svg(), 300, 266),
    ]
    for name, svg_text, width, height in targets:
        svg_path = OUT_DIR / f"{name}.svg"
        svg_path.write_text(svg_text, encoding="utf-8")
        print(f"wrote {svg_path.relative_to(ROOT)}")
        _rasterize(browser, svg_path, width, height, args.scale,
                   OUT_DIR / f"{name}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
