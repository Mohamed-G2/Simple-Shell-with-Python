"""
PowerPoint Presentation Generator for Simple Shell (OS Course Project)
======================================================================
Generates `Simple_Shell_Presentation.pptx` (9 polished widescreen slides)
using `python-pptx` with a cohesive modern dark-slate theme, custom native
PowerPoint diagrams, and crisp non-overlapping layouts.

Usage:
    python generate_presentation.py
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


# =============================================================================
# Theme Constants (Matches the Simple Shell Web Dashboard)
# =============================================================================

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

BG_DARK = RGBColor(0x0B, 0x11, 0x20)        # Deep slate navy background
CARD_BG = RGBColor(0x13, 0x1F, 0x35)        # Card surface
CARD_INNER = RGBColor(0x1B, 0x2A, 0x47)     # Elevated inner surface
BORDER_COL = RGBColor(0x2A, 0x3E, 0x63)     # Crisp subtle border

TEXT_PRIMARY = RGBColor(0xF1, 0xF5, 0xF9)   # Snow white
TEXT_SECONDARY = RGBColor(0x94, 0xA3, 0xB8) # Cool slate gray
TEXT_MUTED = RGBColor(0x64, 0x74, 0x8B)     # Muted footer gray

CYAN = RGBColor(0x38, 0xBD, 0xF8)
EMERALD = RGBColor(0x34, 0xD3, 0x99)
VIOLET = RGBColor(0xA7, 0x8B, 0xFA)
AMBER = RGBColor(0xFB, 0xBF, 0x24)
BLUE = RGBColor(0x60, 0xA5, 0xFA)
ROSE = RGBColor(0xFB, 0x71, 0x85)

FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"


# =============================================================================
# Low-Level Shape & Text Helpers
# =============================================================================

def set_slide_bg(slide, color: RGBColor = BG_DARK) -> None:
    bg = slide.background
    fill = bg.fill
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
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded:
        shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str = "",
    font_size: int = 14,
    color: RGBColor = TEXT_PRIMARY,
    bold: bool = False,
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
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)

    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: List[str],
    font_size: int = 13,
    color: RGBColor = TEXT_SECONDARY,
    bullet_color: RGBColor = CYAN,
    space_after: int = 7,
):
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)

    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.18

        r_dot = p.add_run()
        r_dot.text = "▸ "
        r_dot.font.name = FONT_SANS
        r_dot.font.size = Pt(font_size)
        r_dot.font.bold = True
        r_dot.font.color.rgb = bullet_color

        r_txt = p.add_run()
        r_txt.text = item
        r_txt.font.name = FONT_SANS
        r_txt.font.size = Pt(font_size)
        r_txt.font.color.rgb = color
    return box


def add_arrow(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    color: RGBColor = CYAN,
    direction: str = "right",
):
    shape_map = {
        "right": MSO_SHAPE.RIGHT_ARROW,
        "down": MSO_SHAPE.DOWN_ARROW,
    }
    arr = slide.shapes.add_shape(
        shape_map[direction], Inches(left), Inches(top), Inches(width), Inches(height)
    )
    arr.fill.solid()
    arr.fill.fore_color.rgb = color
    arr.line.fill.background()
    return arr


def add_slide_chrome(slide, slide_num: int, kicker: str, title: str, accent: RGBColor = CYAN) -> None:
    """Apply consistent dark-slate top accent strip, header, divider, and footer."""
    set_slide_bg(slide)

    # Top accent bar
    add_rect(slide, 0, 0, 13.333, 0.06, accent, rounded=False)

    # Kicker
    add_textbox(
        slide,
        left=0.6,
        top=0.20,
        width=10.0,
        height=0.26,
        text=kicker.upper(),
        font_size=10,
        color=accent,
        bold=True,
    )

    # Slide Title
    add_textbox(
        slide,
        left=0.6,
        top=0.49,
        width=12.13,
        height=0.56,
        text=title,
        font_size=26,
        color=TEXT_PRIMARY,
        bold=True,
    )

    # Subtle horizontal rule
    add_rect(slide, 0.6, 1.14, 12.13, 0.02, BORDER_COL, rounded=False)

    # Footer divider + metadata
    add_rect(slide, 0.6, 6.96, 12.13, 0.015, BORDER_COL, rounded=False)
    add_textbox(
        slide,
        left=0.6,
        top=7.02,
        width=8.0,
        height=0.32,
        text="Simple Shell — Operating Systems Course Project",
        font_size=9.5,
        color=TEXT_MUTED,
    )
    add_textbox(
        slide,
        left=10.73,
        top=7.02,
        width=2.0,
        height=0.32,
        text=f"Slide {slide_num} / 9",
        font_size=9.5,
        color=TEXT_MUTED,
        align=PP_ALIGN.RIGHT,
    )


# =============================================================================
# Individual Slide Builders (9 Slides)
# =============================================================================

def build_slide_1_title(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)

    # Decorative left vertical accent bar
    add_rect(slide, 0, 0, 0.16, 7.5, CYAN, rounded=False)
    add_rect(slide, 0.16, 0, 0.06, 7.5, VIOLET, rounded=False)

    # Decorative terminal preview card on top-right
    add_rect(slide, 8.65, 0.85, 4.05, 3.65, CARD_BG, BORDER_COL, border_pt=1.2)
    add_rect(slide, 8.65, 0.85, 4.05, 0.42, CARD_INNER, BORDER_COL, border_pt=1.0, rounded=False)
    add_textbox(
        slide, 8.80, 0.90, 3.7, 0.30,
        text="● ● ●   mini-shell:~/sandbox$",
        font_size=10.5, color=EMERALD, bold=True, font_name=FONT_MONO,
    )
    terminal_sample = (
        "$ ls -la\n"
        "  welcome.txt  students.txt  logs.txt\n\n"
        "$ cat students.txt | grep Ali | wc\n"
        "  3 lines | 27 words | 143 chars\n\n"
        "$ echo \"Hello OS!\" > note.txt\n"
        "[STATUS: SUCCESS · 0.38 ms]"
    )
    add_textbox(
        slide, 8.82, 1.40, 3.72, 2.95,
        text=terminal_sample,
        font_size=10.5, color=TEXT_SECONDARY, font_name=FONT_MONO,
    )

    # Course Kicker Pill
    add_rect(slide, 0.75, 0.92, 3.55, 0.38, CARD_INNER, CYAN, border_pt=1.0)
    add_textbox(
        slide, 0.85, 0.96, 3.35, 0.30,
        text="OPERATING SYSTEMS COURSE PROJECT",
        font_size=10.5, color=CYAN, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # Main Title
    add_textbox(
        slide, 0.72, 1.48, 7.6, 0.92,
        text="Simple Shell",
        font_size=46, color=TEXT_PRIMARY, bold=True,
    )
    add_textbox(
        slide, 0.75, 2.48, 7.6, 0.92,
        text="Command-Line Interpreter &\nLive Execution Flow Dashboard",
        font_size=22, color=CYAN, bold=True,
    )

    # 3 Feature Pills
    pills = [
        ("Lexer & Parser", CYAN),
        ("Pipes & I/O Redirection", VIOLET),
        ("Real-Time Visualizer", EMERALD),
    ]
    px = 0.75
    for label, col in pills:
        w = 2.28 if len(label) > 16 else 1.85
        add_rect(slide, px, 3.70, w, 0.42, CARD_BG, col, border_pt=1.0)
        add_textbox(
            slide, px + 0.05, 3.73, w - 0.10, 0.35,
            text=label, font_size=11, color=col, bold=True,
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
        )
        px += w + 0.16

    # Student / Course Metadata Card
    add_rect(slide, 0.75, 4.95, 11.95, 1.85, CARD_BG, BORDER_COL, border_pt=1.2)
    add_rect(slide, 0.75, 4.95, 0.10, 1.85, EMERALD, rounded=False)

    meta_left = [
        ("Student Name:", "[Enter Student Name]"),
        ("Student ID:", "[Enter Student ID]"),
    ]
    meta_right = [
        ("Course:", "Operating Systems (CS / CE)"),
        ("Instructor / Term:", "[Instructor Name]  ·  [Semester / Year]"),
    ]
    for i, (k, v) in enumerate(meta_left):
        y = 5.22 + i * 0.62
        add_textbox(slide, 1.05, y, 1.50, 0.40, text=k, font_size=12.5, color=TEXT_MUTED, bold=True)
        add_textbox(slide, 2.62, y, 3.55, 0.40, text=v, font_size=13.5, color=TEXT_PRIMARY, bold=True)

    for i, (k, v) in enumerate(meta_right):
        y = 5.22 + i * 0.62
        add_textbox(slide, 6.45, y, 1.82, 0.40, text=k, font_size=12.5, color=TEXT_MUTED, bold=True)
        add_textbox(slide, 8.35, y, 4.15, 0.40, text=v, font_size=13.5, color=TEXT_PRIMARY, bold=True)


def build_slide_2_overview(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 2, "02 · Project Overview", "Project Overview & Core Objectives", CYAN)

    # Top Definition Banner
    add_rect(slide, 0.6, 1.38, 12.13, 1.18, CARD_BG, CYAN, border_pt=1.2)
    add_textbox(
        slide, 0.85, 1.50, 11.6, 0.34,
        text="What Is a Shell in an Operating System?",
        font_size=15, color=CYAN, bold=True,
    )
    add_textbox(
        slide, 0.85, 1.86, 11.6, 0.60,
        text=(
            "A shell is a user-space Command-Line Interpreter (CLI) that translates human-readable text commands into "
            "structured OS filesystem operations, I/O stream redirections, and inter-stage data pipelines."
        ),
        font_size=13.5, color=TEXT_PRIMARY,
    )

    # 3 Equal Columns
    cards = [
        (
            "Core Functional Goals",
            CYAN,
            [
                "Implement an explicit multi-stage OS command pipeline: Lexer → Parser → Executor → Logger.",
                "Support core file/directory commands (ls, cd, mkdir, cat) plus essential utilities (grep, wc, echo, rm).",
                "Provide full I/O redirection (<, >, >>) and multi-stage piping (|).",
                "Deliver clean syntax & runtime error detection.",
            ],
        ),
        (
            "Clean Engineering Scope",
            EMERALD,
            [
                "Built in Python 3 using only the standard library — zero external packages to run the shell or dashboard.",
                "Implemented natively via os & pathlib (no shell forwarding to cmd.exe) for Windows/Linux parity.",
                "Modular, readable source files structured for easy live walkthrough and oral defense.",
                "Dual run modes: Classic CLI (--trace) & Web UI.",
            ],
        ),
        (
            "Safe Sandbox & Observability",
            VIOLET,
            [
                "Auto-creates sandbox_workspace/ pre-populated with welcome.txt, students.txt, and logs.txt.",
                "Path boundary enforcement prevents escaping outside the sandbox during live demos.",
                "Every command generates a structured ExecutionRecord with latency (ms) and status.",
                "Visual Execution Flow Dashboard + JSON/CSV export.",
            ],
        ),
    ]

    col_w = 3.85
    gap = 0.29
    for idx, (heading, col, bullets) in enumerate(cards):
        x = 0.6 + idx * (col_w + gap)
        add_rect(slide, x, 2.82, col_w, 3.92, CARD_BG, BORDER_COL, border_pt=1.1)
        add_rect(slide, x, 2.82, col_w, 0.08, col, rounded=False)
        add_textbox(slide, x + 0.20, 3.04, col_w - 0.40, 0.42, text=heading, font_size=15.5, color=col, bold=True)
        add_bullets(slide, x + 0.18, 3.54, col_w - 0.36, 3.05, bullets, font_size=12.5, bullet_color=col, space_after=9)


def build_slide_3_architecture(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 3, "03 · System Architecture", "Shell REPL Loop & 5-Stage Execution Pipeline", EMERALD)

    stages = [
        ("1. READ", "Raw Command", "Reads input line from CLI prompt or Web HTTP API", CYAN),
        ("2. TOKENIZE", "tokenize()", "Splits quotes & operators; tags COMMAND, ARG, PIPE, REDIR", EMERALD),
        ("3. PARSE", "parse()", "Builds CommandNode[] pipeline; validates syntax rules", VIOLET),
        ("4. EXECUTE", "execute()", "Runs built-ins, wires | pipes & < > >> file streams", AMBER),
        ("5. LOG", "ExecutionRecord", "Captures timing, stdout, stderr & updates live dashboard", BLUE),
    ]

    box_w = 2.13
    arrow_w = 0.25
    gap = 0.06
    start_x = 0.60

    for i, (stage_title, func_name, desc, col) in enumerate(stages):
        x = start_x + i * (box_w + arrow_w + gap * 2)
        add_rect(slide, x, 1.50, box_w, 2.35, CARD_BG, col, border_pt=1.4)
        add_rect(slide, x, 1.50, box_w, 0.42, CARD_INNER, col, border_pt=1.0, rounded=False)
        add_textbox(
            slide, x + 0.08, 1.55, box_w - 0.16, 0.32,
            text=stage_title, font_size=12.5, color=col, bold=True, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            slide, x + 0.10, 2.02, box_w - 0.20, 0.34,
            text=func_name, font_size=12, color=TEXT_PRIMARY, bold=True,
            font_name=FONT_MONO, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            slide, x + 0.12, 2.42, box_w - 0.24, 1.30,
            text=desc, font_size=11.5, color=TEXT_SECONDARY, align=PP_ALIGN.CENTER,
        )

        if i < len(stages) - 1:
            ax = x + box_w + gap
            add_arrow(slide, ax, 2.52, arrow_w, 0.30, color=col, direction="right")

    # REPL Feedback Loop Bar
    add_rect(slide, 0.60, 4.02, 12.13, 0.44, CARD_INNER, BORDER_COL, border_pt=1.0)
    add_textbox(
        slide, 0.75, 4.07, 11.83, 0.34,
        text="↺  REPL Loop: Prompt refreshes with updated CWD (mini-shell:~/sandbox$) and awaits next command until exit",
        font_size=12, color=EMERALD, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # Bottom 2 Architecture Cards
    add_rect(slide, 0.60, 4.68, 5.90, 2.08, CARD_BG, BORDER_COL, border_pt=1.1)
    add_textbox(slide, 0.82, 4.82, 5.45, 0.34, text="Dual Execution Interfaces (Shared Engine)", font_size=14.5, color=CYAN, bold=True)
    add_bullets(
        slide, 0.80, 5.20, 5.50, 1.45,
        [
            "cli.py: Classic terminal REPL supporting --trace for live stage inspection.",
            "server.py + web/index.html: Stdlib ThreadingHTTPServer exposing REST JSON API at localhost:8080.",
            "Single source of truth: both frontends call ShellEngine.run_command().",
        ],
        font_size=12, bullet_color=CYAN, space_after=6,
    )

    add_rect(slide, 6.83, 4.68, 5.90, 2.08, CARD_BG, BORDER_COL, border_pt=1.1)
    add_textbox(slide, 7.05, 4.82, 5.45, 0.34, text="Sandboxed Virtual Filesystem Security", font_size=14.5, color=VIOLET, bold=True)
    add_bullets(
        slide, 7.03, 5.20, 5.50, 1.45,
        [
            "_resolve_path() resolves '.', '..', '~', and relative paths cleanly.",
            "Verifies candidate.relative_to(root_dir) to block directory traversal.",
            "Prevents deleting sandbox root or active working directory via rm.",
        ],
        font_size=12, bullet_color=VIOLET, space_after=6,
    )


def build_slide_4_parsing(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 4, "04 · Parsing Deep-Dive", "Command Lexing & Parsing Walkthrough", VIOLET)

    # Raw Command Bar
    add_rect(slide, 0.60, 1.34, 12.13, 0.62, CARD_BG, CYAN, border_pt=1.2)
    add_textbox(
        slide, 0.80, 1.46, 1.45, 0.36,
        text="RAW INPUT:", font_size=11.5, color=TEXT_MUTED, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(
        slide, 2.35, 1.44, 10.1, 0.40,
        text="cat students.txt | grep Ahmed > result.txt",
        font_size=16.5, color=CYAN, bold=True, font_name=FONT_MONO, valign=MSO_ANCHOR.MIDDLE,
    )

    # Stage 1 Header
    add_textbox(
        slide, 0.60, 2.08, 12.13, 0.32,
        text="STAGE 1 — TOKENIZER / LEXER :  tokenize(raw_cmd)  →  7 Typed Tokens",
        font_size=12, color=EMERALD, bold=True,
    )

    tokens = [
        ("COMMAND", "cat", CYAN),
        ("ARG", "students.txt", EMERALD),
        ("PIPE", "|", VIOLET),
        ("COMMAND", "grep", CYAN),
        ("ARG", "Ahmed", EMERALD),
        ("REDIRECT_OUT", ">", AMBER),
        ("ARG", "result.txt", EMERALD),
    ]
    tok_w = 1.60
    tok_gap = 0.155
    for idx, (t_type, t_val, col) in enumerate(tokens):
        x = 0.60 + idx * (tok_w + tok_gap)
        add_rect(slide, x, 2.45, tok_w, 1.06, CARD_BG, col, border_pt=1.3)
        add_textbox(
            slide, x + 0.04, 2.52, tok_w - 0.08, 0.30,
            text=t_type, font_size=9.5, color=col, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            slide, x + 0.04, 2.86, tok_w - 0.08, 0.48,
            text=t_val, font_size=13.5, color=TEXT_PRIMARY, bold=True, font_name=FONT_MONO,
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
        )

    # Downward Arrow + Stage 2 Header
    add_arrow(slide, 6.48, 3.62, 0.36, 0.34, color=VIOLET, direction="down")
    add_textbox(
        slide, 0.60, 4.02, 12.13, 0.32,
        text="STAGE 2 — PARSER :  parse(tokens)  →  2 Chained CommandNode Objects (Pipeline AST)",
        font_size=12, color=VIOLET, bold=True,
    )

    # CommandNode 1
    add_rect(slide, 0.60, 4.42, 5.25, 2.34, CARD_BG, CYAN, border_pt=1.3)
    add_rect(slide, 0.60, 4.42, 5.25, 0.40, CARD_INNER, CYAN, border_pt=1.0, rounded=False)
    add_textbox(
        slide, 0.78, 4.46, 4.90, 0.32,
        text="CommandNode #1  (Stage 1)", font_size=12.5, color=CYAN, bold=True, font_name=FONT_MONO,
    )
    node1_code = (
        'command     = "cat"\n'
        'args        = ["students.txt"]\n'
        'input_file  = None\n'
        'output_file = None\n'
        'append_mode = False\n'
        '-> Stream: stdout piped into Stage 2'
    )
    add_textbox(
        slide, 0.80, 4.90, 4.88, 1.78,
        text=node1_code, font_size=11.5, color=TEXT_PRIMARY, font_name=FONT_MONO,
    )

    # Center Pipe Connector
    add_rect(slide, 6.02, 5.22, 1.28, 0.74, CARD_INNER, VIOLET, border_pt=1.4)
    add_textbox(
        slide, 6.05, 5.26, 1.22, 0.66,
        text="PIPE  |\nstdout → stdin", font_size=10.5, color=VIOLET, bold=True,
        font_name=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # CommandNode 2
    add_rect(slide, 7.48, 4.42, 5.25, 2.34, CARD_BG, AMBER, border_pt=1.3)
    add_rect(slide, 7.48, 4.42, 5.25, 0.40, CARD_INNER, AMBER, border_pt=1.0, rounded=False)
    add_textbox(
        slide, 7.66, 4.46, 4.90, 0.32,
        text="CommandNode #2  (Stage 2)", font_size=12.5, color=AMBER, bold=True, font_name=FONT_MONO,
    )
    node2_code = (
        'command     = "grep"\n'
        'args        = ["Ahmed"]\n'
        'input_file  = None   (reads Pipe stdin)\n'
        'output_file = "result.txt"\n'
        'append_mode = False  (overwrite mode)\n'
        '-> Stream: writes filtered rows to file'
    )
    add_textbox(
        slide, 7.68, 4.90, 4.88, 1.78,
        text=node2_code, font_size=11.5, color=TEXT_PRIMARY, font_name=FONT_MONO,
    )


def build_slide_5_commands(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 5, "05 · Supported Commands", "Core Required & Helper Built-in Commands", CYAN)

    # Left Column Header
    add_textbox(
        slide, 0.60, 1.32, 5.85, 0.32,
        text="CORE REQUIRED COMMANDS", font_size=11.5, color=CYAN, bold=True,
    )

    core_cmds = [
        ("ls [-l] [-a] [path]", "Lists directory entries sorted folders-first. Supports Unix long format (-l: permissions, size, mtime) and hidden entries (-a).", CYAN),
        ("cd [dir]", "Mutates shell working directory (self.cwd). Supports '..', '.', '~', and relative paths. Built-in so state persists across commands.", EMERALD),
        ("mkdir [-p] <dir>", "Creates one or more directories inside sandbox_workspace/. Supports -p for nested creation and clean duplicate errors.", VIOLET),
        ("cat [file ...]", "Reads and concatenates files to stdout, or passes through piped/redirected stdin when invoked without file arguments.", AMBER),
    ]

    for idx, (syntax, desc, col) in enumerate(core_cmds):
        y = 1.70 + idx * 1.28
        add_rect(slide, 0.60, y, 5.85, 1.14, CARD_BG, BORDER_COL, border_pt=1.1)
        add_rect(slide, 0.60, y, 0.09, 1.14, col, rounded=False)
        add_textbox(
            slide, 0.82, y + 0.08, 5.45, 0.32,
            text=syntax, font_size=13.5, color=col, bold=True, font_name=FONT_MONO,
        )
        add_textbox(
            slide, 0.82, y + 0.42, 5.45, 0.66,
            text=desc, font_size=11.2, color=TEXT_SECONDARY,
        )

    # Right Column Header
    add_textbox(
        slide, 6.80, 1.32, 5.93, 0.32,
        text="HELPER COMMANDS FOR RICH DEMOS (10 UTILITIES)", font_size=11.5, color=EMERALD, bold=True,
    )

    helpers: List[Tuple[str, str, RGBColor]] = [
        ("pwd", "Prints current virtual working directory (~/sandbox/...)", CYAN),
        ("echo [-n]", "Outputs text & quoted strings; ideal with > and >>", CYAN),
        ("touch <file>", "Creates empty file or updates modification timestamp", EMERALD),
        ("rm [-r|-f]", "Deletes files or directories safely inside sandbox", EMERALD),
        ("grep [-i|-n|-v]", "Filters matching lines from file or piped stdin", VIOLET),
        ("wc [-l|-w|-c]", "Counts lines, words, and characters in stream/file", VIOLET),
        ("history [N]", "Displays numbered log of executed session commands", AMBER),
        ("help", "Prints reference table of all built-ins & operators", AMBER),
        ("clear", "Clears terminal screen in both CLI & Web UI", BLUE),
        ("exit", "Terminates interactive CLI session gracefully", BLUE),
    ]

    hw = 2.86
    hh = 0.90
    hgap_x = 0.21
    hgap_y = 0.14
    for idx, (cmd_name, desc, col) in enumerate(helpers):
        col_i = idx % 2
        row_i = idx // 2
        x = 6.80 + col_i * (hw + hgap_x)
        y = 1.70 + row_i * (hh + hgap_y)
        add_rect(slide, x, y, hw, hh, CARD_BG, BORDER_COL, border_pt=1.0)
        add_textbox(
            slide, x + 0.14, y + 0.08, hw - 0.24, 0.30,
            text=cmd_name, font_size=12.5, color=col, bold=True, font_name=FONT_MONO,
        )
        add_textbox(
            slide, x + 0.14, y + 0.38, hw - 0.24, 0.48,
            text=desc, font_size=10.5, color=TEXT_SECONDARY,
        )


def build_slide_6_redirection_piping(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 6, "06 · Streams & IPC", "I/O Redirection & Multi-Stage Piping Mechanism", AMBER)

    # Top Diagram Container
    add_rect(slide, 0.60, 1.38, 12.13, 2.48, CARD_BG, BORDER_COL, border_pt=1.1)
    add_textbox(
        slide, 0.82, 1.50, 11.7, 0.32,
        text="UNIFIED STREAM FLOW MODEL  (stdin → Command Handler → stdout)",
        font_size=11.5, color=TEXT_SECONDARY, bold=True,
    )

    # 5 Stream Flow Boxes inside container
    nodes = [
        ("Input File", "< input.txt", "Reads file into\nstage_stdin", BLUE),
        ("Stage 1", "cat students.txt", "Emits file text\nto pipe buffer", CYAN),
        ("Stage 2", "grep Ali", "Filters stdin,\nemits matches", VIOLET),
        ("Stage 3", "wc", "Counts lines,\nwords & chars", EMERALD),
        ("Destination", "> file / Terminal", "Writes file or\nrenders stdout", AMBER),
    ]
    nw = 1.98
    aw = 0.36
    nx_start = 0.85
    for idx, (top_lbl, mid_lbl, bot_lbl, col) in enumerate(nodes):
        x = nx_start + idx * (nw + aw + 0.10)
        add_rect(slide, x, 1.95, nw, 1.65, CARD_INNER, col, border_pt=1.3)
        add_textbox(slide, x + 0.06, 2.02, nw - 0.12, 0.28, text=top_lbl, font_size=10, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_textbox(slide, x + 0.06, 2.34, nw - 0.12, 0.36, text=mid_lbl, font_size=11.5, color=TEXT_PRIMARY, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER)
        add_textbox(slide, x + 0.08, 2.78, nw - 0.16, 0.72, text=bot_lbl, font_size=10.5, color=TEXT_SECONDARY, align=PP_ALIGN.CENTER)

        if idx < len(nodes) - 1:
            ax = x + nw + 0.05
            add_arrow(slide, ax, 2.63, aw, 0.26, color=col, direction="right")

    # Bottom 4 Operator Detail Cards
    ops = [
        (">", "Output Overwrite", "REDIRECT_OUT", AMBER,
         "Opens output_file in write mode ('w'), replacing prior content.",
         'echo "Hello" > out.txt'),
        (">>", "Output Append", "REDIRECT_APPEND", AMBER,
         "Opens output_file in append mode ('a'), keeping existing lines.",
         'echo "More" >> out.txt'),
        ("<", "Input Redirection", "REDIRECT_IN", BLUE,
         "Loads input_file contents directly into the command's stdin stream.",
         "cat < out.txt"),
        ("|", "Multi-Stage Pipe", "PIPE", VIOLET,
         "Routes stdout of stage N straight into stdin of stage N+1.",
         "cat students.txt | grep Ali | wc"),
    ]

    ow = 2.86
    ogap = 0.23
    for idx, (sym, name, tok_tag, col, desc, ex) in enumerate(ops):
        x = 0.60 + idx * (ow + ogap)
        add_rect(slide, x, 4.12, ow, 2.62, CARD_BG, col, border_pt=1.2)
        add_textbox(slide, x + 0.14, 4.22, 0.72, 0.54, text=sym, font_size=24, color=col, bold=True, font_name=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 0.92, 4.21, ow - 1.04, 0.28, text=name, font_size=12.5, color=TEXT_PRIMARY, bold=True)
        add_textbox(slide, x + 0.92, 4.53, ow - 1.04, 0.24, text=tok_tag, font_size=9, color=col, bold=True, font_name=FONT_MONO)
        add_textbox(slide, x + 0.16, 4.92, ow - 0.32, 0.96, text=desc, font_size=11.5, color=TEXT_SECONDARY)
        add_rect(slide, x + 0.14, 6.02, ow - 0.28, 0.54, CARD_INNER, BORDER_COL, border_pt=0.9)
        add_textbox(
            slide, x + 0.18, 6.08, ow - 0.36, 0.42,
            text=ex, font_size=10, color=TEXT_PRIMARY, font_name=FONT_MONO,
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
        )


def build_slide_7_dashboard(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 7, "07 · Interactive Dashboard", "Execution Flow Visualizer & Command Logs Dashboard", CYAN)

    features = [
        (
            "1. Live 5-Stage Execution Flow Visualizer",
            CYAN,
            [
                "Displays Raw Input → Tokens → Parser AST → Executor Streams → Status side-by-side in real time.",
                "Color-coded token pills make Lexing immediately obvious to observers.",
                "Highlights the exact failing stage (LEXER, PARSER, or EXECUTOR) in red on errors.",
                "Click any row in history to replay its full execution trace.",
            ],
        ),
        (
            "2. Interactive Terminal & One-Click Demo Presets",
            EMERALD,
            [
                "Full dark-mode browser shell served via Python's built-in http.server at localhost:8080.",
                "Supports Up/Down arrow history navigation and Tab autocomplete for commands & filenames.",
                "Includes 5 One-Click Demo Presets (Basic Files, Redirection, Pipe, Pipe+Redirect, Errors).",
                "Zero external frontend frameworks — works 100% offline in any classroom.",
            ],
        ),
        (
            "3. Live Workspace Explorer & File Preview",
            VIOLET,
            [
                "Renders a live recursive tree of sandbox_workspace/ synced on every command.",
                "Highlights the active working directory with a live green CWD badge.",
                "Click any file to inspect its contents immediately after > or >> writes.",
                "Includes a one-click Reset Sandbox button to restore the 3 starter files.",
            ],
        ),
        (
            "4. Command Logs, KPI Analytics & Export",
            AMBER,
            [
                "Tracks Total Commands, Success Rate %, Piped Commands, and Redirected Commands.",
                "Searchable & filterable execution table (Timestamp, Command, Stages, Latency ms, Status).",
                "One-click Export Logs to JSON or CSV for post-session analysis & grading reports.",
                "Powered by structured ExecutionRecord audit objects in ShellEngine.",
            ],
        ),
    ]

    fw = 5.90
    fh = 2.54
    fgap_x = 0.33
    fgap_y = 0.28

    for idx, (title, col, bullets) in enumerate(features):
        col_i = idx % 2
        row_i = idx // 2
        x = 0.60 + col_i * (fw + fgap_x)
        y = 1.40 + row_i * (fh + fgap_y)
        add_rect(slide, x, y, fw, fh, CARD_BG, BORDER_COL, border_pt=1.1)
        add_rect(slide, x, y, fw, 0.07, col, rounded=False)
        add_textbox(slide, x + 0.20, y + 0.18, fw - 0.40, 0.36, text=title, font_size=14.5, color=col, bold=True)
        add_bullets(slide, x + 0.18, y + 0.60, fw - 0.36, 1.85, bullets, font_size=11.8, bullet_color=col, space_after=6)


def build_slide_8_demo_script(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 8, "08 · Live Presentation Script", "Live Demo Sequence — Proving Every Requirement", EMERALD)

    steps = [
        (
            "STEP 1", "Core File Ops", CYAN,
            "ls -la  →  mkdir lab_demo  →  cd lab_demo  →  pwd  →  cd ..",
            "Verifies directory listing flags, folder creation, built-in cd state, and Live Workspace Explorer updates.",
        ),
        (
            "STEP 2", "Redirection > & >>", AMBER,
            'echo "OS Shell Demo" > note.txt  →  echo "Line 2" >> note.txt',
            "Demonstrates quoted string lexing, overwrite (>), append (>>), and live file preview in explorer.",
        ),
        (
            "STEP 3", "Input Redirect <", BLUE,
            "cat < note.txt",
            "Proves file-to-stdin redirection where cat receives stream content without filename arguments.",
        ),
        (
            "STEP 4", "Piping + Redirect", VIOLET,
            "cat students.txt | grep Ali | wc    &    cat students.txt | grep Ahmed > result.txt",
            "Traces 3-stage pipeline stream flow (bytes transferred) and combined pipe + output file redirection.",
        ),
        (
            "STEP 5", "Error Validation", ROSE,
            "echo hello >    |    ls | | wc    |    cd ../../outside",
            "Shows Parser catching syntax errors before execution and Sandbox blocking path escape attempts.",
        ),
    ]

    row_h = 0.96
    row_gap = 0.13
    for idx, (step_num, tag, col, cmd_str, goal) in enumerate(steps):
        y = 1.40 + idx * (row_h + row_gap)
        add_rect(slide, 0.60, y, 12.13, row_h, CARD_BG, BORDER_COL, border_pt=1.0)
        add_rect(slide, 0.60, y, 1.55, row_h, CARD_INNER, col, border_pt=1.1, rounded=False)

        add_textbox(
            slide, 0.66, y + 0.14, 1.43, 0.30,
            text=step_num, font_size=12, color=col, bold=True, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            slide, 0.66, y + 0.46, 1.43, 0.32,
            text=tag, font_size=10, color=TEXT_SECONDARY, bold=True, align=PP_ALIGN.CENTER,
        )

        add_textbox(
            slide, 2.32, y + 0.10, 10.22, 0.38,
            text=cmd_str, font_size=13, color=TEXT_PRIMARY, bold=True, font_name=FONT_MONO,
        )
        add_textbox(
            slide, 2.32, y + 0.50, 10.22, 0.38,
            text=goal, font_size=11.5, color=TEXT_SECONDARY,
        )


def build_slide_9_conclusion(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_chrome(slide, 9, "09 · Conclusion", "Key Takeaways & OS Concepts Applied", VIOLET)

    takeaways = [
        (
            "Command Interpretation",
            CYAN,
            "Clean separation of Lexical Analysis (tokenize) and Syntax Parsing (parse) makes grammar validation predictable and transparent.",
        ),
        (
            "Stream Redirection",
            AMBER,
            "Abstracting input/output as uniform stdin & stdout streams enables <, >, and >> without changing individual command implementations.",
        ),
        (
            "Pipeline Composition",
            VIOLET,
            "Unix-style piping (|) demonstrates how small single-purpose tools (cat, grep, wc) compose into powerful data workflows.",
        ),
        (
            "Safety & Telemetry",
            EMERALD,
            "Sandbox path containment protects the host OS while structured ExecutionRecords enable real-time visualization and auditing.",
        ),
    ]

    tw = 2.86
    tgap = 0.23
    for idx, (title, col, desc) in enumerate(takeaways):
        x = 0.60 + idx * (tw + tgap)
        add_rect(slide, x, 1.45, tw, 2.75, CARD_BG, BORDER_COL, border_pt=1.1)
        add_rect(slide, x, 1.45, tw, 0.08, col, rounded=False)
        add_textbox(slide, x + 0.18, 1.68, tw - 0.36, 0.46, text=title, font_size=14.5, color=col, bold=True)
        add_textbox(slide, x + 0.18, 2.24, tw - 0.36, 1.80, text=desc, font_size=12, color=TEXT_SECONDARY)

    # Bottom Q&A Hero Card
    add_rect(slide, 0.60, 4.55, 12.13, 2.15, CARD_INNER, CYAN, border_pt=1.4)
    add_textbox(
        slide, 0.90, 4.82, 11.53, 0.68,
        text="Thank You!  Questions & Live Demo",
        font_size=30, color=TEXT_PRIMARY, bold=True, align=PP_ALIGN.CENTER,
    )
    add_textbox(
        slide, 0.90, 5.56, 11.53, 0.42,
        text="Web Dashboard: run_dashboard.bat  (http://localhost:8080)    |    CLI Trace Mode: python cli.py --trace",
        font_size=13.5, color=CYAN, bold=True, font_name=FONT_MONO, align=PP_ALIGN.CENTER,
    )
    add_textbox(
        slide, 0.90, 6.06, 11.53, 0.36,
        text="Zero external dependencies · Cross-platform Python 3 · Full Lexer / Parser / Executor Traceability",
        font_size=11.5, color=TEXT_SECONDARY, align=PP_ALIGN.CENTER,
    )


# =============================================================================
# Main Entry Point
# =============================================================================

def generate_deck(output_path: Path) -> Path:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_slide_1_title(prs)
    build_slide_2_overview(prs)
    build_slide_3_architecture(prs)
    build_slide_4_parsing(prs)
    build_slide_5_commands(prs)
    build_slide_6_redirection_piping(prs)
    build_slide_7_dashboard(prs)
    build_slide_8_demo_script(prs)
    build_slide_9_conclusion(prs)

    prs.save(str(output_path))
    return output_path


def main() -> None:
    project_root = Path(__file__).resolve().parent
    out_file = project_root / "Simple_Shell_Presentation.pptx"
    generate_deck(out_file)
    print(f"[OK] Generated 9-slide presentation: {out_file}")


if __name__ == "__main__":
    main()
