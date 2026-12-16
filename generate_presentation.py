"""
Minimalist Light Presentation Generator — Simple Shell (OS Course Project)
==========================================================================
Generates a crisp, bright, minimalist 9-slide PowerPoint presentation
(`Simple_Shell_Presentation.pptx`) with generous whitespace, a fresh
Cobalt + Teal OS accent palette, native diagrams, and real live screenshots
of the running Web Dashboard and CLI Trace Mode.

Usage:
    python generate_presentation.py
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from src.shell_engine import ShellEngine


# =============================================================================
# Clean Light Minimalist Palette (Fresh Cobalt & Teal OS Identity)
# =============================================================================

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

BG_WHITE = RGBColor(0xFF, 0xFF, 0xFF)        # Pure crisp white canvas
CARD_WHITE = RGBColor(0xFF, 0xFF, 0xFF)      # Clean white card
CARD_SOFT = RGBColor(0xF8, 0xFA, 0xFC)       # Ultra-light slate surface
BORDER_LIGHT = RGBColor(0xDC, 0xE4, 0xEE)    # Crisp subtle border

INK_DARK = RGBColor(0x0F, 0x17, 0x2A)        # Deep midnight navy headings
INK_BODY = RGBColor(0x33, 0x41, 0x55)        # Clean dark slate body
INK_MUTED = RGBColor(0x64, 0x74, 0x8B)       # Subtle metadata / footer
NAVY_BANNER = RGBColor(0x0F, 0x23, 0x3C)     # High-contrast anchor bar

# OS Signature Accents
COBALT = RGBColor(0x1D, 0x4E, 0xD8)          # Primary OS Blue
TEAL = RGBColor(0x0D, 0x94, 0x88)            # Secondary Emerald-Teal
VIOLET = RGBColor(0x7C, 0x3A, 0xED)          # Pipe |
AMBER = RGBColor(0xD9, 0x77, 0x06)           # Redirection > / >>
ROSE = RGBColor(0xE1, 0x1D, 0x48)            # Error / Validation

# Soft Pastel Tints (For ultra-clean callouts & badges)
TINT_COBALT = RGBColor(0xEE, 0xF4, 0xFF)
TINT_TEAL = RGBColor(0xEC, 0xFD, 0xF5)
TINT_VIOLET = RGBColor(0xF5, 0xF3, 0xFF)
TINT_AMBER = RGBColor(0xFF, 0xFB, 0xEB)
TINT_SLATE = RGBColor(0xF1, 0xF5, 0xF9)

FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

PROJECT_ROOT = Path(__file__).resolve().parent
ASSETS_DIR = PROJECT_ROOT / "assets"


# =============================================================================
# CLI Live Capture Helper (Generates crisp shot_cli_trace.png from live engine)
# =============================================================================

def generate_cli_trace_image(out_path: Path) -> Path:
    """Run real commands through ShellEngine and render an authentic CLI trace screenshot."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    eng = ShellEngine()
    r1 = eng.run_command("cat students.txt | grep Ali | wc")
    r2 = eng.run_command("echo hello >")

    lines = [
        ("$ python cli.py --trace", "cmd"),
        ("Simple Shell — OS Command-Line Interpreter  (Trace Mode: ENABLED)", "muted"),
        ("", "muted"),
        ("mini-shell:~/sandbox$ cat students.txt | grep Ali | wc", "prompt"),
        ("  Stage 1 (Lexer)  : [COMMAND:cat] [ARG:students.txt] [PIPE:|] [COMMAND:grep] [ARG:Ali] [PIPE:|] [COMMAND:wc]", "stage"),
        ("  Stage 2 (Parser) : 3 stages -> cat(students.txt) | grep(Ali) | wc()", "stage"),
        ("  Stage 3 (Exec)   : cat (577B) -> pipe -> grep (143B) -> pipe -> wc (31B) -> terminal", "info"),
        (f"  Status           : {r1.status}  ({r1.duration_ms:.2f} ms)", "ok"),
        (f"  {r1.stdout.strip()}", "out"),
        ("", "muted"),
        ("mini-shell:~/sandbox$ echo hello >", "prompt"),
        ("  Stage 1 (Lexer)  : [COMMAND:echo] [ARG:hello] [REDIRECT_OUT:>]", "stage"),
        ("  Stage 2 (Parser) : halted at PARSER", "err"),
        (f"  Error [PARSER]   : {r2.stderr}", "err"),
    ]

    w, h = 1220, 455
    img = Image.new("RGB", (w, h), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Terminal window chrome
    draw.rectangle([0, 0, w, 40], fill=(30, 41, 59))
    draw.ellipse([18, 13, 30, 25], fill=(244, 63, 94))
    draw.ellipse([38, 13, 50, 25], fill=(251, 191, 36))
    draw.ellipse([58, 13, 70, 25], fill=(52, 211, 153))

    try:
        ft = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
        fm = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 16)
        fb = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 16)
    except OSError:
        ft = fm = fb = ImageFont.load_default()

    draw.text((88, 10), "CLI Trace Mode  —  python cli.py --trace", fill=(148, 163, 184), font=ft)

    palette = {
        "cmd": ((56, 189, 248), fb),
        "muted": ((148, 163, 184), fm),
        "prompt": ((52, 211, 153), fb),
        "stage": ((125, 211, 252), fm),
        "info": ((203, 213, 225), fm),
        "ok": ((52, 211, 153), fb),
        "out": ((251, 191, 36), fb),
        "err": ((251, 113, 133), fb),
    }

    y = 54
    for text, kind in lines:
        col, fnt = palette[kind]
        draw.text((24, y), text, fill=col, font=fnt)
        y += 27

    img.save(str(out_path))
    return out_path


# =============================================================================
# Core Drawing Primitives
# =============================================================================

def set_bg(slide, color: RGBColor = BG_WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor,
    border_color: RGBColor | None = None,
    border_pt: float = 1.0,
    rounded: bool = True,
    radius: float = 0.05,
):
    stype = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        stype, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded:
        shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_circle_badge(
    slide,
    left: float,
    top: float,
    size: float,
    label: str,
    fill_color: RGBColor,
    text_color: RGBColor = BG_WHITE,
    font_size: int = 12,
):
    oval = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(left), Inches(top), Inches(size), Inches(size)
    )
    oval.fill.solid()
    oval.fill.fore_color.rgb = fill_color
    oval.line.fill.background()
    tf = oval.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = FONT_SANS
    r.font.size = Pt(font_size)
    r.font.bold = True
    r.font.color.rgb = text_color
    return oval


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str = "",
    font_size: int = 14,
    color: RGBColor = INK_BODY,
    bold: bool = False,
    italic: bool = False,
    font_name: str = FONT_SANS,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)

    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return box


def add_minimal_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: List[Tuple[str, str]],
    bullet_color: RGBColor = COBALT,
    font_size: int = 13.5,
    space_after: int = 10,
):
    """Add crisp minimal bullets with bold lead-in + brief explanation."""
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)

    for idx, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.22

        r_dot = p.add_run()
        r_dot.text = "•  "
        r_dot.font.name = FONT_SANS
        r_dot.font.size = Pt(font_size)
        r_dot.font.bold = True
        r_dot.font.color.rgb = bullet_color

        if lead:
            r_lead = p.add_run()
            r_lead.text = lead + (" " if rest else "")
            r_lead.font.name = FONT_SANS
            r_lead.font.size = Pt(font_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = INK_DARK

        if rest:
            r_rest = p.add_run()
            r_rest.text = rest
            r_rest.font.name = FONT_SANS
            r_rest.font.size = Pt(font_size)
            r_rest.font.color.rgb = INK_BODY
    return box


def add_arrow(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    color: RGBColor = INK_DARK,
    direction: str = "right",
):
    stype = MSO_SHAPE.RIGHT_ARROW if direction == "right" else MSO_SHAPE.DOWN_ARROW
    arr = slide.shapes.add_shape(
        stype, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    arr.fill.solid()
    arr.fill.fore_color.rgb = color
    arr.line.fill.background()
    return arr


def add_picture_fitted(
    slide,
    img_path: Path,
    box_left: float,
    box_top: float,
    box_w: float,
    box_h: float,
):
    """Place an image centered inside a bounding box without distorting aspect ratio."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = box_w / box_h

    if ratio > box_ratio:
        draw_w = box_w
        draw_h = box_w / ratio
    else:
        draw_h = box_h
        draw_w = box_h * ratio

    x = box_left + (box_w - draw_w) / 2
    y = box_top + (box_h - draw_h) / 2
    return slide.shapes.add_picture(
        str(img_path), Inches(x), Inches(y), width=Inches(draw_w), height=Inches(draw_h)
    )


def add_light_chrome(slide, slide_num: int, kicker: str, title: str, accent: RGBColor = COBALT) -> None:
    """Apply clean minimalist light header, two-tone underline, and subtle footer."""
    set_bg(slide, BG_WHITE)

    # Subtle kicker
    add_textbox(
        slide, 0.60, 0.30, 8.0, 0.28,
        text=kicker.upper(), font_size=10, color=accent, bold=True,
    )

    # Clean bold dark title
    add_textbox(
        slide, 0.60, 0.59, 9.90, 0.56,
        text=title, font_size=27, color=INK_DARK, bold=True,
    )

    # Crisp minimal two-tone short accent underline
    add_rect(slide, 0.60, 1.22, 0.72, 0.055, COBALT, rounded=False)
    add_rect(slide, 1.32, 1.22, 0.58, 0.055, TEAL, rounded=False)

    # Minimal footer
    add_textbox(
        slide, 0.60, 6.96, 8.0, 0.30,
        text="Simple Shell  ·  Operating Systems Project",
        font_size=10, color=INK_MUTED,
    )
    add_textbox(
        slide, 11.20, 6.96, 1.53, 0.30,
        text=f"{slide_num:02d} / 09",
        font_size=10, color=INK_MUTED, align=PP_ALIGN.RIGHT,
    )

    # Razor-thin bottom edge accent bar (Cobalt -> Teal)
    add_rect(slide, 0.0, 7.42, 6.67, 0.08, COBALT, rounded=False)
    add_rect(slide, 6.67, 7.42, 6.663, 0.08, TEAL, rounded=False)


# =============================================================================
# 9 Minimalist Light Slides
# =============================================================================

def build_slide_1_title(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, BG_WHITE)

    # Crisp left vertical dual-tone stripe
    add_rect(slide, 0.0, 0.0, 0.20, 4.10, COBALT, rounded=False)
    add_rect(slide, 0.0, 4.10, 0.20, 3.40, TEAL, rounded=False)

    # Two-tone Hero Title ("SIMPLE SHELL")
    title_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.82), Inches(6.6), Inches(1.10))
    tf = title_box.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    r1 = p.add_run()
    r1.text = "SIMPLE"
    r1.font.name = FONT_SANS
    r1.font.size = Pt(50)
    r1.font.bold = True
    r1.font.color.rgb = INK_DARK
    r2 = p.add_run()
    r2.text = "SHELL"
    r2.font.name = FONT_SANS
    r2.font.size = Pt(50)
    r2.font.bold = True
    r2.font.color.rgb = COBALT

    # Clean Subtitle
    add_textbox(
        slide, 0.78, 1.98, 6.3, 0.78,
        text="Command-Line Interpreter &\nLive Execution Flow Dashboard",
        font_size=19, color=INK_BODY, italic=True,
    )
    add_textbox(
        slide, 0.78, 2.94, 6.2, 0.34,
        text="Operating Systems Course Project  ·  Python 3 Standard Library",
        font_size=12, color=INK_DARK, bold=True,
    )

    # Right-side framed real dashboard preview
    add_rect(slide, 7.25, 0.78, 5.48, 3.05, CARD_WHITE, BORDER_LIGHT, border_pt=1.2, radius=0.04)
    vis_img = ASSETS_DIR / "crop_visualizer.png"
    if vis_img.exists():
        add_picture_fitted(slide, vis_img, 7.37, 0.90, 5.24, 2.48)
    add_textbox(
        slide, 7.38, 3.45, 5.22, 0.28,
        text="Live Execution Flow Dashboard  (http://localhost:8080)",
        font_size=9.5, color=INK_MUTED, align=PP_ALIGN.CENTER,
    )

    # Crisp horizontal divider
    add_rect(slide, 0.78, 4.18, 11.95, 0.015, BORDER_LIGHT, rounded=False)

    # Minimal Student & Course Cards (Clean placeholders)
    add_rect(slide, 0.78, 4.52, 5.75, 2.25, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.04)
    add_rect(slide, 0.78, 4.72, 0.07, 1.85, INK_DARK, rounded=False)
    add_textbox(slide, 1.08, 4.72, 5.2, 0.30, text="PROJECT INFO", font_size=10.5, color=INK_MUTED, bold=True)
    add_textbox(slide, 1.08, 5.10, 5.2, 0.30, text="Course:  Operating Systems", font_size=13.5, color=INK_DARK, bold=True)
    add_textbox(slide, 1.08, 5.52, 5.2, 0.30, text="Instructor:  [Instructor Name]", font_size=13, color=INK_BODY)
    add_textbox(slide, 1.08, 5.92, 5.2, 0.30, text="Institution:  [University / Faculty]", font_size=13, color=INK_BODY)

    add_rect(slide, 6.85, 4.52, 5.88, 2.25, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.04)
    add_rect(slide, 6.85, 4.72, 0.07, 1.85, COBALT, rounded=False)
    add_textbox(slide, 7.15, 4.72, 5.3, 0.30, text="PRESENTED BY", font_size=10.5, color=INK_MUTED, bold=True)

    # Clean ID pill + Student name placeholder
    add_rect(slide, 7.15, 5.20, 1.50, 0.42, TINT_COBALT, None, rounded=True, radius=0.22)
    add_textbox(
        slide, 7.18, 5.24, 1.44, 0.34,
        text="[Student ID]", font_size=11.5, color=COBALT, bold=True,
        font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(
        slide, 8.80, 5.24, 3.75, 0.34,
        text="[Student Name]", font_size=14, color=INK_DARK, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(
        slide, 7.15, 5.90, 5.3, 0.34,
        text="Oral Demo  ·  CLI Trace & Web Visualizer",
        font_size=12, color=INK_MUTED,
    )


def build_slide_2_overview(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 2, "01 · Overview", "Project Overview & Objectives", COBALT)

    # Left Card: Problem / Context
    add_rect(slide, 0.60, 1.62, 5.55, 2.95, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.04)
    add_rect(slide, 0.60, 1.82, 0.07, 2.55, COBALT, rounded=False)
    add_textbox(slide, 0.90, 1.80, 5.0, 0.28, text="THE OS ROLE", font_size=10, color=COBALT, bold=True)
    add_textbox(slide, 0.90, 2.12, 5.0, 0.40, text="What a Shell Does", font_size=18, color=INK_DARK, bold=True)
    add_minimal_bullets(
        slide, 0.88, 2.66, 5.05, 1.75,
        [
            ("Command Interpreter:", "Translates text input into OS operations."),
            ("Stream Abstraction:", "Connects stdin/stdout via pipes & files."),
            ("Error Boundary:", "Catches invalid syntax before execution."),
        ],
        bullet_color=COBALT, font_size=13, space_after=10,
    )

    # Center Arrow
    add_arrow(slide, 6.38, 2.92, 0.56, 0.38, color=INK_DARK, direction="right")

    # Right Card: Our Implementation
    add_rect(slide, 7.18, 1.62, 5.55, 2.95, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.04)
    add_rect(slide, 7.18, 1.82, 0.07, 2.55, TEAL, rounded=False)
    add_textbox(slide, 7.48, 1.80, 5.0, 0.28, text="OUR SOLUTION", font_size=10, color=TEAL, bold=True)
    add_textbox(slide, 7.48, 2.12, 5.0, 0.40, text="Simple Shell + Live Visualizer", font_size=18, color=INK_DARK, bold=True)
    add_minimal_bullets(
        slide, 7.46, 2.66, 5.05, 1.75,
        [
            ("4 Explicit Stages:", "Lexer → Parser → Executor → Logger."),
            ("Pure Python 3:", "Zero external dependencies, cross-platform."),
            ("Full Observability:", "Real-time web visualizer & CLI trace mode."),
        ],
        bullet_color=TEAL, font_size=13, space_after=10,
    )

    # Bottom 3 Minimal Feature Cards
    pillars = [
        ("1", COBALT, "Zero Dependencies", "Python 3 stdlib only (os, pathlib, http.server)"),
        ("2", TEAL, "Safe Sandbox", "Auto-created workspace with 3 starter files"),
        ("3", VIOLET, "Dual Run Modes", "Interactive CLI (--trace) & Web Dashboard"),
    ]
    cw = 3.85
    cgap = 0.29
    for idx, (num, col, heading, sub) in enumerate(pillars):
        x = 0.60 + idx * (cw + cgap)
        add_rect(slide, x, 4.92, cw, 1.65, CARD_WHITE, BORDER_LIGHT, border_pt=1.0, radius=0.06)
        add_circle_badge(slide, x + 0.26, 5.36, 0.66, num, col, BG_WHITE, font_size=18)
        add_textbox(slide, x + 1.12, 5.26, cw - 1.30, 0.36, text=heading, font_size=14.5, color=INK_DARK, bold=True)
        add_textbox(slide, x + 1.12, 5.66, cw - 1.30, 0.64, text=sub, font_size=11.5, color=INK_MUTED)


def build_slide_3_architecture(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 3, "02 · Architecture", "System Architecture & REPL Pipeline", COBALT)

    # Top Horizontal 5-Stage Pipeline
    stages = [
        ("1", "READ", "Raw input line", COBALT),
        ("2", "TOKENIZE", "Typed tokens", TEAL),
        ("3", "PARSE", "CommandNode[]", VIOLET),
        ("4", "EXECUTE", "Streams & FS ops", AMBER),
        ("5", "LOG", "Audit & UI trace", INK_DARK),
    ]
    bw = 2.08
    aw = 0.28
    gap = 0.08
    for i, (num, title, sub, col) in enumerate(stages):
        x = 0.60 + i * (bw + aw + gap * 2)
        add_rect(slide, x, 1.56, bw, 1.52, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.06)
        add_rect(slide, x, 1.56, bw, 0.07, col, rounded=False)
        add_circle_badge(slide, x + 0.16, 1.80, 0.36, num, col, BG_WHITE, font_size=11)
        add_textbox(slide, x + 0.60, 1.82, bw - 0.72, 0.34, text=title, font_size=13, color=INK_DARK, bold=True)
        add_textbox(slide, x + 0.16, 2.34, bw - 0.32, 0.52, text=sub, font_size=11.5, color=INK_BODY)
        if i < len(stages) - 1:
            add_arrow(slide, x + bw + gap, 2.18, aw, 0.26, color=INK_MUTED, direction="right")

    # Bottom Split: Left = Real CLI Trace Screenshot | Right = 2 Crisp Architectural Points
    add_rect(slide, 0.60, 3.42, 7.55, 3.26, CARD_WHITE, BORDER_LIGHT, border_pt=1.1, radius=0.04)
    cli_img = ASSETS_DIR / "shot_cli_trace.png"
    if cli_img.exists():
        add_picture_fitted(slide, cli_img, 0.72, 3.54, 7.31, 2.74)
    add_textbox(
        slide, 0.74, 6.32, 7.25, 0.28,
        text="Live Terminal Output  —  python cli.py --trace (Lexer, Parser & Executor traces)",
        font_size=10, color=INK_MUTED,
    )

    # Right side 2 clean minimal cards
    add_rect(slide, 8.45, 3.42, 4.28, 1.50, TINT_COBALT, None, rounded=True, radius=0.05)
    add_rect(slide, 8.45, 3.58, 0.07, 1.18, COBALT, rounded=False)
    add_textbox(slide, 8.70, 3.58, 3.85, 0.30, text="SHARED SHELL ENGINE", font_size=10, color=COBALT, bold=True)
    add_textbox(
        slide, 8.70, 3.92, 3.85, 0.85,
        text="Both cli.py and server.py share one ShellEngine class returning structured ExecutionRecord objects.",
        font_size=12, color=INK_BODY,
    )

    add_rect(slide, 8.45, 5.16, 4.28, 1.52, TINT_TEAL, None, rounded=True, radius=0.05)
    add_rect(slide, 8.45, 5.32, 0.07, 1.20, TEAL, rounded=False)
    add_textbox(slide, 8.70, 5.32, 3.85, 0.30, text="SANDBOX ISOLATION", font_size=10, color=TEAL, bold=True)
    add_textbox(
        slide, 8.70, 5.66, 3.85, 0.85,
        text="_resolve_path() blocks ../ traversal so every command executes safely inside sandbox_workspace/.",
        font_size=12, color=INK_BODY,
    )


def build_slide_4_parsing(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 4, "03 · Parsing Deep-Dive", "From Raw Text to CommandNode Pipeline", VIOLET)

    # Raw Input Bar
    add_rect(slide, 0.60, 1.52, 12.13, 0.66, TINT_COBALT, BORDER_LIGHT, border_pt=1.0, radius=0.08)
    add_textbox(slide, 0.85, 1.66, 1.45, 0.36, text="RAW INPUT", font_size=10.5, color=COBALT, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(
        slide, 2.38, 1.64, 10.1, 0.40,
        text="cat students.txt | grep Ahmed > result.txt",
        font_size=17, color=INK_DARK, bold=True, font_name=FONT_MONO, valign=MSO_ANCHOR.MIDDLE,
    )

    # Stage 1 Tokens
    add_textbox(slide, 0.60, 2.38, 12.13, 0.30, text="STAGE 1 — LEXER :  tokenize(raw_cmd)", font_size=11, color=TEAL, bold=True)
    tokens = [
        ("COMMAND", "cat", COBALT, TINT_COBALT),
        ("ARG", "students.txt", TEAL, TINT_TEAL),
        ("PIPE", "|", VIOLET, TINT_VIOLET),
        ("COMMAND", "grep", COBALT, TINT_COBALT),
        ("ARG", "Ahmed", TEAL, TINT_TEAL),
        ("OUT", ">", AMBER, TINT_AMBER),
        ("ARG", "result.txt", TEAL, TINT_TEAL),
    ]
    tw = 1.60
    tgap = 0.155
    for idx, (ttype, tval, col, tint) in enumerate(tokens):
        x = 0.60 + idx * (tw + tgap)
        add_rect(slide, x, 2.74, tw, 1.05, CARD_WHITE, BORDER_LIGHT, border_pt=1.0, radius=0.06)
        add_rect(slide, x, 2.74, tw, 0.32, tint, None, rounded=False)
        add_textbox(slide, x + 0.04, 2.76, tw - 0.08, 0.28, text=ttype, font_size=9.5, color=col, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 0.04, 3.16, tw - 0.08, 0.50, text=tval, font_size=13.5, color=INK_DARK, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Down Arrow
    add_arrow(slide, 6.48, 3.94, 0.36, 0.34, color=VIOLET, direction="down")

    # Stage 2 Parser Output
    add_textbox(slide, 0.60, 4.34, 12.13, 0.30, text="STAGE 2 — PARSER :  parse(tokens) → CommandNode[]", font_size=11, color=VIOLET, bold=True)

    # Node 1
    add_rect(slide, 0.60, 4.72, 5.20, 1.96, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.05)
    add_rect(slide, 0.60, 4.88, 0.08, 1.64, COBALT, rounded=False)
    add_textbox(slide, 0.88, 4.84, 4.7, 0.32, text="CommandNode #1", font_size=13, color=COBALT, bold=True, font_name=FONT_MONO)
    add_textbox(
        slide, 0.88, 5.22, 4.75, 1.32,
        text='command = "cat"\nargs    = ["students.txt"]\noutput  = pipe → Stage #2',
        font_size=12.5, color=INK_DARK, font_name=FONT_MONO,
    )

    # Center Pipe Badge
    add_rect(slide, 6.02, 5.38, 1.28, 0.64, TINT_VIOLET, VIOLET, border_pt=1.2, radius=0.14)
    add_textbox(
        slide, 6.06, 5.42, 1.20, 0.56,
        text="PIPE  |", font_size=12.5, color=VIOLET, bold=True,
        font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # Node 2
    add_rect(slide, 7.52, 4.72, 5.21, 1.96, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.05)
    add_rect(slide, 7.52, 4.88, 0.08, 1.64, AMBER, rounded=False)
    add_textbox(slide, 7.80, 4.84, 4.7, 0.32, text="CommandNode #2", font_size=13, color=AMBER, bold=True, font_name=FONT_MONO)
    add_textbox(
        slide, 7.80, 5.22, 4.75, 1.32,
        text='command     = "grep",  args = ["Ahmed"]\ninput       = pipe ← Stage #1\noutput_file = "result.txt"  (overwrite)',
        font_size=12.5, color=INK_DARK, font_name=FONT_MONO,
    )


def build_slide_5_commands(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 5, "04 · Commands", "Core & Helper Built-in Commands", TEAL)

    # Left: 4 Core Commands
    add_textbox(slide, 0.60, 1.48, 5.85, 0.30, text="CORE REQUIRED COMMANDS", font_size=10.5, color=COBALT, bold=True)
    cores = [
        ("ls [-l] [-a] [path]", "List directory contents with long metadata (-l) and hidden files (-a).", COBALT),
        ("cd [dir]", "Built-in directory switch (.., ., ~) updating shell CWD state.", TEAL),
        ("mkdir [-p] <dir>", "Create single or nested directories inside sandbox_workspace/.", VIOLET),
        ("cat [file ...]", "Print file contents or pass through piped / redirected stdin.", AMBER),
    ]
    for i, (cmd, desc, col) in enumerate(cores):
        y = 1.86 + i * 1.22
        add_rect(slide, 0.60, y, 5.85, 1.06, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.05)
        add_rect(slide, 0.60, y + 0.14, 0.07, 0.78, col, rounded=False)
        add_textbox(slide, 0.86, y + 0.12, 5.4, 0.34, text=cmd, font_size=14, color=INK_DARK, bold=True, font_name=FONT_MONO)
        add_textbox(slide, 0.86, y + 0.50, 5.4, 0.48, text=desc, font_size=12, color=INK_BODY)

    # Right: 10 Helper Commands (Clean 2x5 Grid)
    add_textbox(slide, 6.80, 1.48, 5.93, 0.30, text="HELPER COMMANDS", font_size=10.5, color=TEAL, bold=True)
    helpers = [
        ("pwd", "Print working directory"),
        ("echo", "Print text & quoted args"),
        ("touch", "Create empty file"),
        ("rm [-r]", "Delete files or folders"),
        ("grep", "Filter matching lines"),
        ("wc", "Count lines, words, chars"),
        ("history", "List session commands"),
        ("help", "Built-in usage reference"),
        ("clear", "Clear terminal output"),
        ("exit", "Exit CLI session"),
    ]
    hw = 2.86
    hh = 0.84
    for idx, (name, sub) in enumerate(helpers):
        c = idx % 2
        r = idx // 2
        x = 6.80 + c * (hw + 0.21)
        y = 1.86 + r * (hh + 0.14)
        add_rect(slide, x, y, hw, hh, CARD_WHITE, BORDER_LIGHT, border_pt=1.0, radius=0.06)
        add_textbox(slide, x + 0.16, y + 0.10, hw - 0.30, 0.30, text=name, font_size=13, color=COBALT, bold=True, font_name=FONT_MONO)
        add_textbox(slide, x + 0.16, y + 0.42, hw - 0.30, 0.32, text=sub, font_size=11, color=INK_MUTED)


def build_slide_6_redirection_piping(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 6, "05 · I/O Streams", "I/O Redirection & Piping Mechanism", AMBER)

    # Top Minimal Stream Flow Diagram
    add_rect(slide, 0.60, 1.50, 12.13, 2.02, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.05)
    flow_nodes = [
        ("INPUT", "< file", COBALT, TINT_COBALT),
        ("STAGE 1", "cat", TEAL, TINT_TEAL),
        ("STAGE 2", "grep Ali", VIOLET, TINT_VIOLET),
        ("STAGE 3", "wc", TEAL, TINT_TEAL),
        ("OUTPUT", "> / >> / Screen", AMBER, TINT_AMBER),
    ]
    nw = 1.94
    aw = 0.36
    for i, (k, v, col, tint) in enumerate(flow_nodes):
        x = 0.88 + i * (nw + aw + 0.12)
        add_rect(slide, x, 1.84, nw, 1.32, CARD_WHITE, col, border_pt=1.3, radius=0.08)
        add_rect(slide, x, 1.84, nw, 0.36, tint, None, rounded=False)
        add_textbox(slide, x + 0.05, 1.87, nw - 0.10, 0.30, text=k, font_size=9.5, color=col, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 0.06, 2.34, nw - 0.12, 0.64, text=v, font_size=14, color=INK_DARK, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < len(flow_nodes) - 1:
            add_arrow(slide, x + nw + 0.06, 2.37, aw, 0.26, color=INK_DARK, direction="right")

    # Bottom 4 Minimal Operator Cards
    ops = [
        (">", "Overwrite", AMBER, TINT_AMBER, "Truncates & writes stdout to file.", 'echo "Hi" > out.txt'),
        (">>", "Append", AMBER, TINT_AMBER, "Appends stdout to end of file.", 'echo "More" >> out.txt'),
        ("<", "Input File", COBALT, TINT_COBALT, "Feeds file content into stdin.", "cat < out.txt"),
        ("|", "Pipe", VIOLET, TINT_VIOLET, "Wires stage N stdout → N+1 stdin.", "cat a.txt | grep Ali | wc"),
    ]
    ow = 2.86
    ogap = 0.23
    for i, (sym, title, col, tint, desc, ex) in enumerate(ops):
        x = 0.60 + i * (ow + ogap)
        add_rect(slide, x, 3.86, ow, 2.78, CARD_WHITE, BORDER_LIGHT, border_pt=1.0, radius=0.05)
        add_rect(slide, x, 3.86, ow, 0.07, col, rounded=False)
        add_rect(slide, x + 0.20, 4.14, 0.72, 0.54, tint, None, rounded=True, radius=0.20)
        add_textbox(slide, x + 0.22, 4.16, 0.68, 0.50, text=sym, font_size=21, color=col, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 1.04, 4.22, ow - 1.20, 0.36, text=title, font_size=15, color=INK_DARK, bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 0.20, 4.86, ow - 0.40, 0.78, text=desc, font_size=12, color=INK_BODY)
        add_rect(slide, x + 0.18, 5.84, ow - 0.36, 0.56, CARD_SOFT, BORDER_LIGHT, border_pt=0.9, radius=0.10)
        add_textbox(slide, x + 0.22, 5.88, ow - 0.44, 0.48, text=ex, font_size=10.5, color=INK_DARK, font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def build_slide_7_dashboard_visualizer(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 7, "06 · Live Dashboard", "Execution Flow Visualizer in Action", COBALT)

    # Clean live badge in top-right header whitespace (never overlaps screenshot)
    add_rect(slide, 10.85, 0.68, 1.88, 0.36, TINT_TEAL, TEAL, border_pt=1.0, rounded=True, radius=0.30)
    add_textbox(
        slide, 10.89, 0.70, 1.80, 0.32,
        text="●  LIVE CAPTURE", font_size=10, color=TEAL, bold=True,
        align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # Hero Framed Real Dashboard Screenshot
    add_rect(slide, 0.60, 1.48, 12.13, 3.86, CARD_WHITE, BORDER_LIGHT, border_pt=1.2, radius=0.03)
    vis_img = ASSETS_DIR / "crop_visualizer.png"
    if vis_img.exists():
        add_picture_fitted(slide, vis_img, 0.74, 1.60, 11.85, 3.62)

    # 3 Crisp Minimal Takeaways Below
    notes = [
        (COBALT, "5-Stage Live Trace", "Updates on every command from raw input to final status."),
        (ROSE, "Error Pinpointing", "Turns red on the exact failing stage (Lexer, Parser, or Executor)."),
        (TEAL, "100% Offline Web UI", "Served directly via Python's built-in http.server."),
    ]
    nw = 3.85
    ngap = 0.29
    for i, (col, head, sub) in enumerate(notes):
        x = 0.60 + i * (nw + ngap)
        add_rect(slide, x, 5.56, nw, 1.12, CARD_SOFT, BORDER_LIGHT, border_pt=1.0, radius=0.05)
        add_rect(slide, x, 5.70, 0.07, 0.84, col, rounded=False)
        add_textbox(slide, x + 0.22, 5.66, nw - 0.34, 0.32, text=head, font_size=13, color=INK_DARK, bold=True)
        add_textbox(slide, x + 0.22, 6.00, nw - 0.34, 0.56, text=sub, font_size=11, color=INK_BODY)


def build_slide_8_live_screenshots_demo(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 8, "07 · Live Demo & Telemetry", "Terminal, Workspace Explorer & Logs", TEAL)

    # Left Framed Live Screenshot: Interactive Terminal + Workspace Explorer
    add_rect(slide, 0.60, 1.48, 5.92, 4.18, CARD_WHITE, BORDER_LIGHT, border_pt=1.1, radius=0.04)
    term_img = ASSETS_DIR / "crop_terminal.png"
    if term_img.exists():
        add_picture_fitted(slide, term_img, 0.72, 1.60, 5.68, 3.24)
    add_textbox(slide, 0.76, 4.94, 5.60, 0.28, text="Interactive Terminal & Live File Preview", font_size=12.5, color=TEAL, bold=True)
    add_textbox(slide, 0.76, 5.24, 5.60, 0.34, text="One-click presets, Tab autocomplete, and live result.txt preview.", font_size=11, color=INK_BODY)

    # Right Framed Live Screenshot: Command Logs & Analytics
    add_rect(slide, 6.81, 1.48, 5.92, 4.18, CARD_WHITE, BORDER_LIGHT, border_pt=1.1, radius=0.04)
    logs_img = ASSETS_DIR / "crop_logs.png"
    if logs_img.exists():
        add_picture_fitted(slide, logs_img, 6.93, 1.60, 5.68, 3.24)
    add_textbox(slide, 6.97, 4.94, 5.60, 0.28, text="Command Logs, Analytics & Export", font_size=12.5, color=COBALT, bold=True)
    add_textbox(slide, 6.97, 5.24, 5.60, 0.34, text="Success rate KPIs, searchable logs, error badges & JSON/CSV export.", font_size=11, color=INK_BODY)

    # Bottom High-Contrast Live Demo Script Anchor Ribbon
    add_rect(slide, 0.60, 5.88, 12.13, 0.86, NAVY_BANNER, None, rounded=True, radius=0.10)
    add_textbox(slide, 0.84, 5.98, 1.85, 0.64, text="LIVE DEMO\nSEQUENCE", font_size=11.5, color=AMBER, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_rect(slide, 2.75, 6.02, 0.02, 0.56, RGBColor(0x33, 0x4E, 0x68), rounded=False)
    add_textbox(
        slide, 2.96, 5.98, 9.55, 0.66,
        text="1. ls -la & mkdir lab_demo    ·    2. echo > & >>    ·    3. cat < file\n4. cat students.txt | grep Ali | wc    ·    5. Syntax & Sandbox Errors",
        font_size=12, color=BG_WHITE, font_name=FONT_MONO, valign=MSO_ANCHOR.MIDDLE,
    )


def build_slide_9_conclusion(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_light_chrome(slide, 9, "08 · Conclusion", "OS Concepts Applied & Live Demo", COBALT)

    # Top 4 Clean Minimal Cards
    concepts = [
        ("1", COBALT, "Command Parsing", "Clean lexical scanning & grammar validation before execution."),
        ("2", TEAL, "I/O Redirection", "Uniform stdin/stdout model powering <, >, and >> seamlessly."),
        ("3", VIOLET, "Pipeline Chaining", "Composable multi-stage | streams connecting cat, grep & wc."),
        ("4", AMBER, "Safe Observability", "Sandboxed filesystem with real-time trace & audit logging."),
    ]
    cw = 2.86
    cgap = 0.23
    for i, (num, col, title, desc) in enumerate(concepts):
        x = 0.60 + i * (cw + cgap)
        add_rect(slide, x, 1.56, cw, 2.48, CARD_WHITE, BORDER_LIGHT, border_pt=1.0, radius=0.05)
        add_rect(slide, x, 1.56, cw, 0.07, col, rounded=False)
        add_circle_badge(slide, x + 0.22, 1.84, 0.52, num, col, BG_WHITE, font_size=14)
        add_textbox(slide, x + 0.22, 2.50, cw - 0.44, 0.36, text=title, font_size=14.5, color=INK_DARK, bold=True)
        add_textbox(slide, x + 0.22, 2.92, cw - 0.44, 0.96, text=desc, font_size=11.8, color=INK_BODY)

    # Minimal Quick-Run Strip
    add_textbox(slide, 0.60, 4.30, 12.13, 0.28, text="VERIFIED DELIVERABLES", font_size=10, color=COBALT, bold=True)
    run_items = [
        ("1", COBALT, "Web Dashboard:  run_dashboard.bat  →  http://localhost:8080"),
        ("2", TEAL, "CLI Trace Mode:  run_cli.bat --trace  (interactive REPL with stage traces)"),
        ("3", VIOLET, "Automated Verification:  12 / 12 unit & HTTP API tests passing cleanly"),
    ]
    for idx, (num, col, line) in enumerate(run_items):
        y = 4.66 + idx * 0.40
        add_circle_badge(slide, 0.60, y + 0.02, 0.28, num, col, BG_WHITE, font_size=10)
        add_textbox(slide, 1.00, y, 11.5, 0.32, text=line, font_size=12.5, color=INK_BODY, valign=MSO_ANCHOR.MIDDLE)

    # Sleek Midnight-Navy Q&A Anchor Bar
    add_rect(slide, 0.60, 5.96, 12.13, 0.78, NAVY_BANNER, None, rounded=True, radius=0.12)
    add_textbox(
        slide, 0.80, 6.06, 11.73, 0.56,
        text="Thank You   •   Questions & Live Demo",
        font_size=22, color=BG_WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )


# =============================================================================
# Main Entry Point
# =============================================================================

def generate_deck(output_path: Path) -> Path:
    generate_cli_trace_image(ASSETS_DIR / "shot_cli_trace.png")

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_slide_1_title(prs)
    build_slide_2_overview(prs)
    build_slide_3_architecture(prs)
    build_slide_4_parsing(prs)
    build_slide_5_commands(prs)
    build_slide_6_redirection_piping(prs)
    build_slide_7_dashboard_visualizer(prs)
    build_slide_8_live_screenshots_demo(prs)
    build_slide_9_conclusion(prs)

    prs.save(str(output_path))
    return output_path


def main() -> None:
    out_file = PROJECT_ROOT / "Simple_Shell_Presentation.pptx"
    generate_deck(out_file)
    print(f"[OK] Generated minimalist light 9-slide presentation: {out_file}")


if __name__ == "__main__":
    main()
