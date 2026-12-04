"""Build the defense deck: docs/presentation/KF8253_defense.pptx.

Style follows the author's ENGR 850 deck (teal headings, light background, Arial, footer).
Run: python tools/make_slides.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "presentation" / "KF8253_defense.pptx"

TEAL = RGBColor(0x00, 0x67, 0x47)
TEAL_LIGHT = RGBColor(0xE3, 0xF1, 0xEC)
AMBER = RGBColor(0xB4, 0x53, 0x09)
AMBER_LIGHT = RGBColor(0xFE, 0xF3, 0xC7)
RED = RGBColor(0xB9, 0x1C, 0x1C)
RED_LIGHT = RGBColor(0xFE, 0xE2, 0xE2)
BG = RGBColor(0xF8, 0xFA, 0xFC)
TEXT = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CODE_BG = RGBColor(0x1E, 0x29, 0x3B)
CODE_FG = RGBColor(0xE2, 0xE8, 0xF0)
CODE_CMT = RGBColor(0x94, 0xA3, 0xB8)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)

FONT = "Arial"
MONO = "Consolas"
FOOTER = "ENGR 895  |  Fall 2026  |  SFSU"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
W = prs.slide_width
H = prs.slide_height

slide_no = 0


# ---------------------------------------------------------------- helpers
def _font(run, size, color=TEXT, bold=False, name=FONT, italic=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic


def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, line_w=1):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, content, size=18, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=FONT, italic=False):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = content if isinstance(content, list) else [content]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = ln
        _font(r, size, color, bold, name, italic)
    return tb


def bullets(slide, x, y, w, h, items, size=18, gap=6):
    """items: str, or (str, level), or ('**bold**: rest', level)."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for it in items:
        txt, lvl = (it, 0) if isinstance(it, str) else it
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        indent = 0.32 + 0.35 * lvl
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(indent))))
        pPr.set("indent", str(int(-Inches(0.25))))
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•" if lvl == 0 else "–"})
        buclr = pPr.makeelement(qn("a:buClr"), {})
        srgb = buclr.makeelement(qn("a:srgbClr"), {"val": "006747" if lvl == 0 else "6B7280"})
        buclr.append(srgb)
        pPr.append(buclr)
        pPr.append(bu)
        sz = size if lvl == 0 else size - 2
        if "**" in txt:
            parts = txt.split("**")
            for i, part in enumerate(parts):
                if part:
                    r = p.add_run()
                    r.text = part
                    _font(r, sz, TEXT if lvl == 0 else MUTED, bold=(i % 2 == 1))
        else:
            r = p.add_run()
            r.text = txt
            _font(r, sz, TEXT if lvl == 0 else MUTED)
    return tb


def code(slide, x, y, w, h, src, size=11, title=None):
    box(slide, x, y, w, h, fill=CODE_BG, shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.03
    top = y
    if title:
        text(slide, x + Inches(0.15), y + Inches(0.08), w - Inches(0.3), Inches(0.3), title,
             size=10, color=CODE_CMT, name=MONO)
        top = y + Inches(0.3)
    tb = slide.shapes.add_textbox(x + Inches(0.15), top + Inches(0.08), w - Inches(0.3),
                                  h - (top - y) - Inches(0.16))
    tf = tb.text_frame
    tf.word_wrap = False
    for i, ln in enumerate(src.strip("\n").split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        stripped = ln.lstrip()
        if stripped.startswith("//"):
            r = p.add_run()
            r.text = ln
            _font(r, size, CODE_CMT, name=MONO)
        elif "//" in ln:
            a, b = ln.split("//", 1)
            r = p.add_run()
            r.text = a
            _font(r, size, CODE_FG, name=MONO)
            r = p.add_run()
            r.text = "//" + b
            _font(r, size, CODE_CMT, name=MONO)
        else:
            r = p.add_run()
            r.text = ln if ln else " "
            _font(r, size, CODE_FG, name=MONO)
    return tb


def table(slide, x, y, w, rows, col_w=None, size=13, row_h=0.42, header_fill=TEAL,
          highlight=None):
    nrows, ncols = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nrows, ncols, x, y, w, Inches(row_h * nrows))
    t = gt.table
    tblPr = t._tbl.tblPr
    style = tblPr.find(qn("a:tableStyleId"))
    if style is not None:
        style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # no style, table grid
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = Inches(cw)
    for r in range(nrows):
        t.rows[r].height = Inches(row_h)
        for c in range(ncols):
            cell = t.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            val = rows[r][c]
            tf = cell.text_frame
            tf.word_wrap = True
            tf.paragraphs[0].text = ""
            run = tf.paragraphs[0].add_run()
            run.text = str(val)
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_fill
                _font(run, size, WHITE, bold=True)
            else:
                cell.fill.solid()
                fill = WHITE if r % 2 else RGBColor(0xF1, 0xF5, 0xF9)
                if highlight and r in highlight:
                    fill = highlight[r]
                cell.fill.fore_color.rgb = fill
                _font(run, size, TEXT, bold=(c == 0))
    return gt


def new_slide(title, kicker=None):
    global slide_no
    slide_no += 1
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    box(s, 0, 0, Inches(0.12), H, fill=TEAL)
    text(s, Inches(0.55), Inches(0.25), Inches(8), Inches(0.3), "San Francisco State University",
         size=11, color=MUTED)
    if kicker:
        text(s, Inches(8.5), Inches(0.25), Inches(4.4), Inches(0.3), kicker, size=11,
             color=AMBER, bold=True, align=PP_ALIGN.RIGHT)
    text(s, Inches(0.55), Inches(0.55), Inches(12.3), Inches(0.8), title, size=30, color=TEAL,
         bold=True)
    box(s, Inches(0.6), Inches(1.35), Inches(1.2), Inches(0.05), fill=AMBER)
    text(s, Inches(0.55), Inches(7.0), Inches(6), Inches(0.3), FOOTER, size=10, color=MUTED)
    text(s, Inches(11.8), Inches(7.0), Inches(1.0), Inches(0.3), str(slide_no), size=10,
         color=MUTED, align=PP_ALIGN.RIGHT)
    return s


def notes(slide, txt):
    slide.notes_slide.notes_text_frame.text = txt.strip()


def stat(slide, x, y, w, h, big, small, color=TEAL, fill=WHITE):
    b = box(slide, x, y, w, h, fill=fill, line=BORDER, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    b.adjustments[0] = 0.08
    text(slide, x, y + Inches(0.15), w, Inches(0.8), big, size=34, color=color, bold=True,
         align=PP_ALIGN.CENTER)
    text(slide, x + Inches(0.1), y + Inches(0.95), w - Inches(0.2), h - Inches(1.0), small,
         size=13, color=TEXT, align=PP_ALIGN.CENTER)


def node(slide, x, y, w, h, label, fill=WHITE, line=TEAL, size=13, bold=True, color=TEXT,
         sub=None):
    b = box(slide, x, y, w, h, fill=fill, line=line, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            line_w=1.5)
    b.adjustments[0] = 0.15
    tf = b.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.05)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    _font(r, size, color, bold)
    if sub:
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sub
        _font(r2, size - 3, MUTED)
    return b


def arrow(slide, x1, y1, x2, y2, color=TEAL, dashed=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
    c.line.color.rgb = color
    c.line.width = Pt(1.75)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    if dashed:
        prst = ln.makeelement(qn("a:prstDash"), {"val": "dash"})
        ln.insert(0, prst) if False else ln.append(prst)
    return c


def callout(slide, x, y, w, h, title, body, fill=AMBER_LIGHT, color=AMBER, size=14):
    b = box(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    b.adjustments[0] = 0.06
    box(slide, x, y, Inches(0.08), h, fill=color)
    text(slide, x + Inches(0.25), y + Inches(0.12), w - Inches(0.4), Inches(0.35), title,
         size=size, color=color, bold=True)
    text(slide, x + Inches(0.25), y + Inches(0.5), w - Inches(0.4), h - Inches(0.6), body,
         size=size - 1, color=TEXT)


def placeholder(slide, x, y, w, h, label):
    b = box(slide, x, y, w, h, fill=WHITE, line=AMBER, line_w=2)
    ln = b.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
    text(slide, x, y + h / 2 - Inches(0.6), w, Inches(1.2), label, size=16, color=AMBER,
         bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


L = Inches(0.6)          # left margin
CW = Inches(12.1)        # content width
TOP = Inches(1.65)       # content top

# ================================================================= 1 title
slide_no += 1
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = TEAL
box(s, Inches(0.6), Inches(0.6), Inches(0.08), Inches(6.3), fill=AMBER)
text(s, Inches(1.0), Inches(0.7), Inches(11), Inches(0.4), "San Francisco State University",
     size=18, color=WHITE)
text(s, Inches(1.0), Inches(1.1), Inches(11), Inches(0.4),
     "School of Engineering  |  ENGR 895 Culminating Experience", size=16,
     color=RGBColor(0xC8, 0xE6, 0xDA))
text(s, Inches(1.0), Inches(2.0), Inches(12.0), Inches(1.6),
     ["Coverage-Driven SystemVerilog Verification", "of the KF8253 Programmable Interval Timer"],
     size=34, color=WHITE, bold=True)
text(s, Inches(1.0), Inches(3.75), Inches(11), Inches(0.5),
     "A class-based testbench that checks an Intel 8253 clone against the Intel datasheet",
     size=18, color=RGBColor(0xC8, 0xE6, 0xDA), italic=True)
text(s, Inches(1.0), Inches(5.0), Inches(11), Inches(1.4),
     ["Dharini Patel (924972630)", "MS Electrical and Computer Engineering",
      "Project defense  |  December 4, 2026"], size=18, color=WHITE)
notes(s, """
Good morning. My name is Dharini Patel, and this is my ENGR 895 culminating project:
coverage-driven SystemVerilog verification of the KF8253 programmable interval timer.
KF8253 is an open-source RTL clone of the Intel 8253 timer chip. I did not design it. My work
is the testbench that checks it, and I check it against the Intel datasheet, not against the
RTL itself. Over the next 50 minutes I'll show the plan, the testbench, the results, and the
bugs the testbench found.
""")

# ================================================================= 2 agenda
s = new_slide("Agenda")
items = [
    ("1", "Motivation and goals", "Why verification, the three questions this project answers"),
    ("2", "The design under test", "Intel 8253 and the KF8253 RTL"),
    ("3", "Verification plan", "42 requirements from the datasheet, 7 environment rules"),
    ("4", "Testbench architecture", "Interface, transaction, drivers, monitors, model, scoreboard"),
    ("5", "Checking and coverage", "16 assertions, 12 covergroups, directed and random tests"),
    ("6", "Results", "Regression, waveforms, coverage closure"),
    ("7", "Findings", "5 RTL defects, 9 datasheet gaps, 10/10 injected bugs caught"),
    ("8", "Conclusion", "Lessons, limitations, future work"),
]
for i, (n, t, d) in enumerate(items):
    col, row = divmod(i, 4)
    x = L + Inches(6.15) * col
    y = TOP + Inches(1.25) * row + Inches(0.1)
    c = box(s, x, y, Inches(0.75), Inches(0.75), fill=TEAL, shape=MSO_SHAPE.OVAL)
    text(s, x, y + Inches(0.12), Inches(0.75), Inches(0.5), n, size=22, color=WHITE, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, x + Inches(0.95), y - Inches(0.02), Inches(5), Inches(0.4), t, size=20, bold=True)
    text(s, x + Inches(0.95), y + Inches(0.4), Inches(5), Inches(0.4), d, size=14, color=MUTED)
notes(s, """
This is the plan for the talk. I'll start with why this matters, then the design, then the
verification plan I wrote from the datasheet. The biggest part is the testbench itself. Then
results, and then what the testbench found: five RTL defects and a fault-injection study that
measures how good the testbench is.
""")

# ================================================================= 3 motivation
s = new_slide("Motivation: verification is the bottleneck")
stat(s, L, TOP + Inches(0.1), Inches(3.7), Inches(2.0), "14%",
     "of IC/ASIC projects reached first-silicon success (Wilson Research Group, 2024)")
stat(s, L + Inches(4.2), TOP + Inches(0.1), Inches(3.7), Inches(2.0), "Most",
     "respins trace back to logic or functional flaws")
stat(s, L + Inches(8.4), TOP + Inches(0.1), Inches(3.7), Inches(2.0), "Coverage",
     "says what the stimulus reached, not whether a bug would be noticed")
bullets(s, L, TOP + Inches(2.5), CW, Inches(3), [
    "**Industry answer:** coverage-driven verification. Constrained-random stimulus, a "
    "self-checking scoreboard, assertions, and functional coverage that says when testing is done.",
    "**The gap:** 100% coverage only means every planned case happened. A testbench with weak "
    "checks can hit 100% and still miss bugs.",
    "**This project:** build a coverage-driven testbench, then measure it a second way by "
    "injecting bugs into the RTL and checking that the testbench catches them.",
], size=18, gap=12)
notes(s, """
Why does this matter? The 2024 Wilson Research Group study found only 14 percent of chip
projects got working first silicon, the lowest in over twenty years, and most respins come
from functional bugs. That is what simulation-based verification is meant to catch.
The standard approach is coverage-driven verification. But coverage has a blind spot: it tells
you the stimulus reached a case, not that your checker would notice a wrong answer there.
So in this project I measure the testbench two ways: coverage, and bug injection.
""")

# ================================================================= 4 goals
s = new_slide("Project goals: three questions")
qs = [
    ("Q1", "Can a hand-built, spec-driven SystemVerilog testbench verify this design to "
           "coverage closure with free, browser-based tools?", "Yes: 100% functional coverage on VCS"),
    ("Q2", "Does the RTL match the Intel datasheet? Where it doesn't, can each difference be "
           "reproduced and documented?", "5 defects, each with its own test"),
    ("Q3", "How good is the testbench at catching bugs, measured separately from coverage?",
     "10 of 10 injected bugs caught"),
]
for i, (q, body, ans) in enumerate(qs):
    y = TOP + Inches(0.1) + Inches(1.6) * i
    box(s, L, y, CW, Inches(1.4), fill=WHITE, line=BORDER, shape=MSO_SHAPE.ROUNDED_RECTANGLE
        ).adjustments[0] = 0.08
    box(s, L, y, Inches(1.1), Inches(1.4), fill=TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE
        ).adjustments[0] = 0.08
    text(s, L, y + Inches(0.42), Inches(1.1), Inches(0.6), q, size=26, color=WHITE, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, L + Inches(1.35), y + Inches(0.15), Inches(7.2), Inches(1.2), body, size=17)
    text(s, L + Inches(8.7), y + Inches(0.15), Inches(3.3), Inches(1.1), ans, size=16,
         color=TEAL, bold=True, anchor=MSO_ANCHOR.MIDDLE)
notes(s, """
The project answers three questions. First, can I verify this design to coverage closure with
a hand-built testbench and free tools: EDA Playground with Synopsys VCS. Second, does the RTL
actually match the Intel datasheet, and where it doesn't, can I prove it with a test. Third,
how good is my testbench, measured independently of coverage. The answers are on the right,
and the rest of the talk shows the evidence for each.
""")

# ================================================================= 5 8253
s = new_slide("The Intel 8253 programmable interval timer")
bullets(s, L, TOP, Inches(6.2), Inches(5), [
    "**Three independent 16-bit down-counters**, each with a CLK input, a GATE input and an "
    "OUT pin",
    "**CPU bus** to program and read the counters: CS, RD, WR, A1:A0, 8-bit data",
    "**Control word** picks the counter, the read/load format, the mode and binary or BCD",
    "**Six modes**: one-shot, rate generator, square wave, strobes",
    "**Count 0 = largest count**: 65,536 in binary, 10,000 in BCD",
    "Used in the original IBM PC for the system tick, DRAM refresh and the speaker",
], size=17, gap=10)
# block diagram
bx = L + Inches(6.8)
node(s, bx, TOP + Inches(0.1), Inches(2.0), Inches(1.0), "Data bus", sub="D7:D0")
node(s, bx, TOP + Inches(1.4), Inches(2.0), Inches(1.0), "Read/Write logic", sub="CS RD WR A1 A0")
node(s, bx, TOP + Inches(2.7), Inches(2.0), Inches(1.0), "Control word register")
for i in range(3):
    y = TOP + Inches(0.1) + Inches(1.3) * i
    node(s, bx + Inches(3.0), y, Inches(2.3), Inches(1.0), f"Counter {i}", fill=TEAL_LIGHT,
         sub="CLK  GATE  ->  OUT")
    arrow(s, bx + Inches(2.0), y + Inches(0.5), bx + Inches(3.0), y + Inches(0.5))
text(s, bx, TOP + Inches(4.0), Inches(5.3), Inches(0.6), "Simplified from the Intel datasheet "
     "block diagram (p. 1-307)", size=11, color=MUTED, italic=True)
notes(s, """
A quick refresher on the 8253. It has three independent 16-bit down-counters. Each counter has
its own clock input, a gate input that enables or triggers counting, and an output pin.
The CPU programs it over an 8-bit bus: first a control word that says which counter, how the
count is loaded, which mode, and binary or BCD, then the count itself.
One detail that matters later: loading a count of zero means the maximum count, 65,536 in
binary or 10,000 in BCD.
""")

# ================================================================= 6 control word + modes
s = new_slide("Control word and the six modes")
table(s, L, TOP, Inches(5.6), [
    ["Bits", "Field", "Meaning"],
    ["D7:D6", "SC", "Select counter 0, 1, 2 (11 illegal)"],
    ["D5:D4", "RL", "00 latch, 01 LSB, 10 MSB, 11 LSB then MSB"],
    ["D3:D1", "M", "Mode 0 to 5"],
    ["D0", "BCD", "0 binary, 1 BCD"],
], col_w=[1.0, 0.9, 3.7], size=14, row_h=0.5)
table(s, L + Inches(6.0), TOP, Inches(6.1), [
    ["Mode", "Name", "GATE role"],
    ["0", "Interrupt on terminal count", "Level: low pauses"],
    ["1", "Programmable one-shot", "Rising edge triggers"],
    ["2", "Rate generator", "Level + edge reloads"],
    ["3", "Square wave", "Level + edge reloads"],
    ["4", "Software-triggered strobe", "Level: low pauses"],
    ["5", "Hardware-triggered strobe", "Rising edge triggers"],
], col_w=[0.8, 3.0, 2.3], size=14, row_h=0.5)
callout(s, L, TOP + Inches(3.0), Inches(5.6), Inches(2.0), "Why this is hard to verify",
        "6 modes x 3 load formats x binary/BCD x 3 counters = 108 configurations, and the "
        "GATE behaves differently in each mode. Directed tests alone cannot reach all of it.")
notes(s, """
The control word is one byte. SC picks the counter, RL picks how the count is loaded and read:
low byte only, high byte only, or both. M is the mode and the last bit selects BCD.
The six modes are on the right. The important column is the gate: in modes 0 and 4 it's a
level that pauses counting, in 1 and 5 a rising edge triggers, and in 2 and 3 it does both.
Three counters times six modes times three load formats times binary or BCD gives 108
configurations, which is why this needs random stimulus and coverage, not just directed tests.
""")

# ================================================================= 7 KF8253
s = new_slide("Design under test: KF8253")
table(s, L, TOP, Inches(6.0), [
    ["Module", "Role"],
    ["KF8253", "Top: bus, three counters"],
    ["KF8253_Control_Logic", "Bus decode, write strobes"],
    ["KF8253_Counter (x3)", "One counter: load, modes, read"],
], col_w=[2.6, 3.4], size=14, row_h=0.5)
bullets(s, L, TOP + Inches(2.3), Inches(6.0), Inches(3), [
    "Open-source SystemVerilog, MIT licence, about 810 lines",
    "Vendored unmodified: **nothing under dut/ was ever edited**",
    "Original repo has a directed testbench with **no self-checking**",
], size=16, gap=10)
callout(s, L + Inches(6.5), TOP, Inches(5.6), Inches(2.4), "Key difference from the real chip",
        "The 8253 is asynchronous. KF8253 is fully synchronous: one system clock samples "
        "every input, including each counter's CLK and GATE, on its falling edge.")
callout(s, L + Inches(6.5), TOP + Inches(2.7), Inches(5.6), Inches(2.3), "What that means for "
        "the testbench", "The system clock must run well above the counter clocks, and some "
        "input timing the real chip accepts is not seen by the RTL. These became environment "
        "rules C1 to C7.", fill=TEAL_LIGHT, color=TEAL)
notes(s, """
The design is KF8253, an open-source SystemVerilog clone, about 810 lines in three modules.
I kept it unmodified the whole time; every check attaches from outside with bind.
The important architectural difference: the real 8253 is asynchronous, but KF8253 samples
everything, including the counter clock and gate, on a system clock. So the testbench needs
some rules the real chip doesn't, which I'll show in two slides.
""")

# ================================================================= 8 datasheet is the spec
s = new_slide("Why the datasheet, not the RTL, is the specification")
node(s, L, TOP + Inches(0.3), Inches(3.2), Inches(1.3), "Intel 8253 datasheet",
     fill=TEAL_LIGHT, sub="pp. 1-307 to 1-317")
node(s, L + Inches(4.4), TOP, Inches(3.2), Inches(0.9), "Reference model")
node(s, L + Inches(4.4), TOP + Inches(1.0), Inches(3.2), Inches(0.9), "Assertions + coverage")
node(s, L + Inches(8.8), TOP + Inches(0.3), Inches(3.2), Inches(1.3), "KF8253 RTL",
     fill=AMBER_LIGHT, line=AMBER, sub="checked, never trusted")
arrow(s, L + Inches(3.2), TOP + Inches(0.95), L + Inches(4.4), TOP + Inches(0.45))
arrow(s, L + Inches(3.2), TOP + Inches(0.95), L + Inches(4.4), TOP + Inches(1.45))
arrow(s, L + Inches(7.6), TOP + Inches(0.45), L + Inches(8.8), TOP + Inches(0.95))
arrow(s, L + Inches(7.6), TOP + Inches(1.45), L + Inches(8.8), TOP + Inches(0.95))
bullets(s, L, TOP + Inches(2.4), CW, Inches(3), [
    "A model written from the RTL copies the RTL's bugs, and the comparison always passes.",
    "So every expected value comes from the datasheet, each rule commented with its page number.",
    "The RTL is used only for what the datasheet can't give: port names, the sampling edge, and "
    "internal signal names for binding assertions.",
    "**Result:** all five RTL defects in this project were found because the model followed the "
    "datasheet.",
], size=17, gap=10)
notes(s, """
This is the most important decision in the project. If I had written the reference model by
reading the RTL, I would copy its bugs, and every comparison would pass. So the model, the
assertions and the coverage all come from the Intel datasheet, with page numbers in the code
comments. I use the RTL only for things the datasheet can't tell me, like port names.
This is exactly why the testbench found five real defects.
""")

# ================================================================= 9 verification plan
s = new_slide("Verification plan: 42 requirements")
table(s, L, TOP, Inches(6.6), [
    ["Group", "Requirements", "Examples"],
    ["Bus interface", "R1 to R6", "Address decode, CS blocks access"],
    ["Control word", "R7 to R13", "SC=11 ignored, latch keeps mode"],
    ["Count loading", "R14 to R17", "Load on CLK rise then fall"],
    ["Modes", "R18 to R31", "OUT timing in all 6 modes"],
    ["Gate", "R32 to R34", "Level vs edge per mode"],
    ["Read and latch", "R35 to R39", "Latched value, 2-byte order"],
    ["BCD", "R40, R41", "Digit borrows, count 0 = 10,000"],
    ["RTL-defined", "R42", "State after reset"],
], col_w=[1.8, 1.6, 3.2], size=13, row_h=0.46)
callout(s, L + Inches(7.0), TOP, Inches(5.1), Inches(2.1), "Traceability rule",
        "Every requirement names the assertion, coverage bin or test that checks it. "
        "No requirement is left without a check.", fill=TEAL_LIGHT, color=TEAL)
code(s, L + Inches(7.0), TOP + Inches(2.4), Inches(5.1), Inches(1.75), """
// R29: the mode 4 strobe lasts one CLK
a_m4_strobe_one_clk: assert property (...)
""", size=12, title="Example: requirement ID in the code")
notes(s, """
I read the datasheet section by section and turned it into 42 numbered requirements in eight
groups, from the bus interface to BCD counting. The rule I followed: every requirement must
name the check that covers it, an assertion, a coverage bin, or a test, so nothing in the plan
is untested. The requirement IDs also appear in the code comments, so you can trace a check
back to the datasheet.
""")

# ================================================================= 10 constraints
s = new_slide("Environment rules for a synchronous RTL")
table(s, L, TOP, CW, [
    ["ID", "Rule enforced by the stimulus", "Reason"],
    ["C1", "System clock at least 4x the fastest counter clock", "RTL samples CLK with no synchronizer"],
    ["C2", "RD and WR low for at least 2 system clocks", "A shorter pulse is never sampled"],
    ["C3", "RD and WR never low together", "Not in the datasheet truth table"],
    ["C4", "Two-byte reads finish before the next count write", "Datasheet pp. 1-313, 1-314"],
    ["C5", "Reset before the first control word", "The DUT adds a reset pin"],
    ["C6", "CLK and GATE change on the system-clock rising edge", "Half a cycle from the RTL's sampling edge"],
    ["C7", "GATE changes only while CLK is low, held across a CLK rise", "Datasheet samples GATE at CLK rise (tGS, tGH)"],
], col_w=[0.7, 5.9, 5.5], size=14, row_h=0.5)
text(s, L, TOP + Inches(4.3), CW, Inches(0.8), "Each rule is legal per the datasheet's timing. "
     "Where breaking a rule exposes a real defect, that case has its own directed test.",
     size=15, color=TEAL, bold=True)
notes(s, """
Because KF8253 is synchronous, the stimulus follows seven rules. For example C1: the system
clock must be at least four times faster than a counter clock, otherwise the RTL can miss a
counter clock edge. C7 came from a model bug I found early: the datasheet says the gate is
sampled at the CLK rising edge, so a gate pulse that no CLK rise can see is illegal input.
These rules aren't hiding problems: each one is backed by the datasheet's timing, and where
breaking a rule shows a real defect, that case has its own test.
""")

# ================================================================= 11 architecture
s = new_slide("Testbench architecture")
y0 = TOP + Inches(0.2)
node(s, L, y0 + Inches(1.6), Inches(1.9), Inches(1.3), "Test", fill=TEAL_LIGHT,
     sub="directed / random")
node(s, L + Inches(2.5), y0 + Inches(0.6), Inches(2.0), Inches(1.0), "bus_driver", sub="CPU bus")
node(s, L + Inches(2.5), y0 + Inches(2.9), Inches(2.0), Inches(1.0), "cnt_driver",
     sub="CLK, GATE (C6, C7)")
node(s, L + Inches(5.1), y0 + Inches(1.6), Inches(1.5), Inches(1.3), "pit_if", fill=WHITE,
     sub="clocking blocks")
node(s, L + Inches(7.2), y0 + Inches(1.6), Inches(1.7), Inches(1.3), "KF8253", fill=AMBER_LIGHT,
     line=AMBER, sub="DUT")
node(s, L + Inches(5.0), y0 - Inches(0.25), Inches(1.7), Inches(0.9), "bus_monitor")
node(s, L + Inches(5.0), y0 + Inches(3.85), Inches(1.7), Inches(0.9), "out_monitor")
node(s, L + Inches(9.6), y0 + Inches(1.6), Inches(2.4), Inches(1.3), "scoreboard",
     fill=TEAL_LIGHT, sub="compares every OUT and read")
node(s, L + Inches(9.6), y0 - Inches(0.1), Inches(2.4), Inches(1.1), "3 x reference model",
     sub="from the datasheet")
node(s, L + Inches(9.6), y0 + Inches(3.5), Inches(2.4), Inches(1.1), "pit_cov",
     sub="12 covergroups")
node(s, L + Inches(7.2), y0 + Inches(3.85), Inches(1.7), Inches(0.9), "16 SVA", fill=WHITE,
     line=AMBER, sub="bound to RTL")
arrow(s, L + Inches(1.9), y0 + Inches(2.1), L + Inches(2.5), y0 + Inches(1.1))
arrow(s, L + Inches(1.9), y0 + Inches(2.4), L + Inches(2.5), y0 + Inches(3.4))
arrow(s, L + Inches(4.5), y0 + Inches(1.1), L + Inches(5.1), y0 + Inches(1.9))
arrow(s, L + Inches(4.5), y0 + Inches(3.4), L + Inches(5.1), y0 + Inches(2.6))
arrow(s, L + Inches(6.6), y0 + Inches(2.25), L + Inches(7.2), y0 + Inches(2.25))
arrow(s, L + Inches(5.85), y0 + Inches(1.6), L + Inches(5.85), y0 + Inches(0.65))
arrow(s, L + Inches(5.85), y0 + Inches(2.9), L + Inches(5.85), y0 + Inches(3.85))
arrow(s, L + Inches(6.7), y0 + Inches(0.2), L + Inches(9.6), y0 + Inches(1.8))
arrow(s, L + Inches(6.7), y0 + Inches(4.3), L + Inches(9.6), y0 + Inches(2.7))
arrow(s, L + Inches(10.8), y0 + Inches(1.6), L + Inches(10.8), y0 + Inches(1.0))
arrow(s, L + Inches(10.8), y0 + Inches(2.9), L + Inches(10.8), y0 + Inches(3.5))
arrow(s, L + Inches(8.05), y0 + Inches(3.85), L + Inches(8.05), y0 + Inches(2.9), color=AMBER)
text(s, L, y0 + Inches(4.85), CW, Inches(0.4), "Monitors rebuild everything from pins only. "
     "Mailboxes connect monitors to the scoreboard.", size=13, color=MUTED, italic=True)
notes(s, """
Here is the whole testbench. The test creates stimulus. The bus driver runs the CPU bus, and
the counter driver runs the three counter clocks and gates while enforcing rules C6 and C7.
Both drive the DUT through the interface. Two monitors watch the pins only: the bus monitor
rebuilds bus transactions, and the output monitor reports every counter clock edge with the OUT
and GATE levels. They send everything through mailboxes to the scoreboard, which steps three
reference models, one per counter, and compares. The scoreboard also samples coverage. The 16
assertions are bound straight onto the RTL. Every UVM role is here, written by hand.
""")

# ================================================================= 12 components table
s = new_slide("Components and size")
table(s, L, TOP, Inches(8.3), [
    ["Component", "File", "Lines"],
    ["Interface", "pit_if.sv", "41"],
    ["Transaction", "bus_txn.svh", "49"],
    ["Bus driver and monitor", "bus_driver.svh, bus_monitor.svh", "173"],
    ["Counter driver", "cnt_driver.svh", "127"],
    ["OUT monitor", "out_monitor.svh", "89"],
    ["Reference model", "pit_counter_model.svh", "341"],
    ["Scoreboard", "scoreboard.svh", "134"],
    ["Coverage", "pit_cov.svh", "283"],
    ["Environment, test base", "pit_env.svh", "245"],
    ["Tests", "t_smoke, t_bus_decode, t_directed, t_random", "941"],
    ["Assertions", "pit_assertions.sv", "306"],
], col_w=[2.6, 4.7, 1.0], size=13, row_h=0.39)
stat(s, L + Inches(8.8), TOP, Inches(3.3), Inches(1.9), "~2,860", "lines of SystemVerilog "
     "testbench")
stat(s, L + Inches(8.8), TOP + Inches(2.2), Inches(3.3), Inches(1.9), "810", "lines of RTL "
     "under test", color=AMBER)
notes(s, """
In numbers: about 2,860 lines of testbench for 810 lines of RTL, roughly 3.5 to 1, which is
normal for verification. The largest pieces are the tests, the reference model and the
assertions. All classes live in one package because EDA Playground compiles only two top
files; the rest are included.
""")

# ================================================================= 13 top + clock + reset
s = new_slide("Top level: clock generation and reset", kicker="Rubric: clock, reset")
code(s, L, TOP, Inches(6.2), Inches(4.9), """
module tb_top;
    import pit_pkg::*;

    // 100 MHz system clock
    logic clock = 1'b0;
    always #5 clock = ~clock;

    pit_if pif (clock);

    KF8253 dut (
        .clock           (clock),
        .reset           (pif.reset),
        .chip_select_n   (pif.cs_n),
        .read_enable_n   (pif.rd_n),
        .write_enable_n  (pif.wr_n),
        .address         (pif.addr),
        ...
        .counter_2_out   (pif.cnt_out[2])
    );
""", size=12, title="tb/tb_top.sv")
code(s, L + Inches(6.5), TOP, Inches(5.6), Inches(2.9), """
task reset();
    vif.drv_cb.reset <= 1'b1;
    vif.drv_cb.cs_n  <= 1'b1;
    vif.drv_cb.rd_n  <= 1'b1;
    vif.drv_cb.wr_n  <= 1'b1;
    repeat (3) @(vif.drv_cb);
    vif.drv_cb.reset <= 1'b0;
    repeat (3) @(vif.drv_cb);
endtask
""", size=12, title="tb/bus_driver.svh")
bullets(s, L + Inches(6.5), TOP + Inches(3.1), Inches(5.6), Inches(2), [
    "Counter clocks come from cnt_driver at 1/4 or slower (C1)",
    "Reset between every scenario, then 2 primed CLKs",
    "+TEST and +SEED select the test from the command line",
], size=14, gap=6)
notes(s, """
The top module generates a 100 megahertz system clock, instantiates the interface and the DUT,
and picks the test from the command line with plus-TEST and plus-SEED. The counter clocks are
separate, made by the counter driver at a quarter of the system clock or slower.
Reset holds the bus idle and reset high for three clocks, then releases it. Every scenario
starts with a reset and two counter clocks, so the RTL's gate edge detector has a known
starting level.
""")

# ================================================================= 14 interface
s = new_slide("Interface: pit_if")
code(s, L, TOP, Inches(7.0), Inches(4.95), """
interface pit_if (input logic clock);
    // Bus
    logic        reset = 1'b1;
    logic        cs_n  = 1'b1;
    logic        rd_n  = 1'b1;
    logic        wr_n  = 1'b1;
    logic [1:0]  addr  = 2'b00;
    logic [7:0]  data_in = 8'h00;
    logic [7:0]  data_out;
    // Counter I/O, indexed by counter number
    logic [2:0]  cnt_clk  = 3'b000;
    logic [2:0]  cnt_gate = 3'b111;
    logic [2:0]  cnt_out;

    clocking drv_cb @(posedge clock);
        default input #1step output #1;
        output reset, cs_n, rd_n, wr_n, addr,
               data_in, cnt_clk, cnt_gate;
    endclocking

    clocking mon_cb @(posedge clock);
        default input #1step;
        input reset, cs_n, ... cnt_out;
    endclocking
endinterface
""", size=10, title="tb/pit_if.sv")
bullets(s, L + Inches(7.4), TOP, Inches(4.7), Inches(5), [
    "One interface bundles the bus and all three counters' CLK, GATE and OUT",
    "**drv_cb** for the drivers, **mon_cb** for the monitors",
    "The DUT samples on the **falling** edge, so the testbench drives and samples on the "
    "**rising** edge",
    "Drives get half a cycle of setup; outputs have settled when sampled. No races.",
], size=16, gap=10)
notes(s, """
The interface bundles every DUT pin: the CPU bus and the clock, gate and output of all three
counters. It has two clocking blocks, one for driving and one for monitoring.
The design choice here: the DUT samples on the falling edge of the system clock, so the
testbench drives and samples on the rising edge. That gives half a cycle of setup in both
directions and removes any race between testbench and DUT.
""")

# ================================================================= 15 transaction
s = new_slide("Transaction class and constraints", kicker="Rubric: randomization, constraints")
code(s, L, TOP, Inches(7.4), Inches(4.95), """
class bus_txn;
    rand bus_kind_e    kind;      // CTRL_WORD, LATCH, WRITE, READ
    rand bit [1:0]     sel, rl, addr;
    rand bit [2:0]     mode;
    rand bit           bcd;
    rand bit [7:0]     data;
    rand int unsigned  pulse_cycles, idle_cycles;

    constraint c_sel_legal { sel != 2'b11; }

    // p. 1-308 address table
    constraint c_addr {
        if (kind inside {CTRL_WORD, LATCH}) addr == 2'b11;
        else                                addr == sel;
    }

    // p. 1-310 control word, p. 1-314 latch command
    constraint c_ctrl {
        kind == CTRL_WORD -> rl != 2'b00;
        kind == LATCH     -> rl == 2'b00;
        kind inside {CTRL_WORD, LATCH} ->
            data == {sel, rl, mode, bcd};
    }
    constraint c_pulse { pulse_cycles inside {[2:4]}; }  // C2
endclass
""", size=10, title="tb/bus_txn.svh")
bullets(s, L + Inches(7.8), TOP, Inches(4.3), Inches(5), [
    "One object = one CPU bus access",
    "Constraints come from datasheet pages, cited in the comments",
    "Directed tests reuse the same class with **randomize() with {...}**",
    "**c_sel_legal** can be turned off to reach the illegal SC=11 on purpose",
], size=16, gap=10)
notes(s, """
This is the transaction: one CPU bus access. All the fields are rand, and the constraints keep
every access legal per the datasheet, with the page number in each comment. For example, a
control word must go to address 3, and its data byte is built from the select, RL, mode and BCD
fields. Pulse length follows rule C2.
Directed tests use the same class with randomize-with to pin certain fields, and I can switch
off one constraint to test the illegal select value on purpose.
""")

# ================================================================= 16 random generation
s = new_slide("Constrained-random stimulus", kicker="Rubric: random generation, applying inputs")
code(s, L, TOP, Inches(7.4), Inches(3.4), """
class count_stim;
    rand int unsigned value;   // the count as a number
    constraint c_range {
        value inside {[1:2000]};
        (mode inside {2, 3}) -> value >= 2;
        bcd -> value <= 9999;
        // :/ spreads each weight over its range
        value dist { [1:2]     :/ 10, [3:15]    :/ 50,
                     [16:300]  :/ 30, [301:2000]:/ 10 };
    }
    constraint c_rl {   // the value must fit the bytes RL allows
        (rl == 2'b01) -> value <= (bcd ? 99 : 255);
        (rl == 2'b10) -> value inside {[1:3]};
    }
endclass
""", size=11, title="tb/tests/t_random.svh")
bullets(s, L + Inches(7.8), TOP, Inches(4.3), Inches(5), [
    "**800 steps per seed**, all three counters at once",
    "Each step picks: control word, load, reload, latch, read, gate change or a run of CLKs",
    "Modes, RL formats and BCD all random (BCD 50%)",
    "5 seeds in the regression",
    "Stays legal and away from the 5 known defects, so **any random failure is new**",
], size=15, gap=8)
callout(s, L, TOP + Inches(3.65), Inches(7.4), Inches(1.3), "Weights are per range (:/), not "
        "per value (:=)", "With := the 1,700 values from 301 to 2,000 buried N=1 and N=2. Found "
        "in coverage triage (slide 31).", size=13)
notes(s, """
The random test runs 800 steps per seed across all three counters at once. Each step is a
random action: program a counter, load or reload a count, latch, read, change a gate, or let
the clocks run. Mode, load format and BCD are random.
The count values use a weighted distribution. Small counts get the most weight because that's
where the corner cases are. Note the slash-colon: it weights each range as a whole. I
originally used colon-equals, which weights every value separately, so the 1,700 large values
drowned out counts of 1 and 2. Coverage caught that, and I'll come back to it.
""")

# ================================================================= 17 drivers
s = new_slide("Drivers: bus and counter clock/gate")
code(s, L, TOP, Inches(6.0), Inches(2.6), """
// bus_driver: one access, pin level
vif.drv_cb.addr    <= t.addr;
vif.drv_cb.data_in <= t.data;
vif.drv_cb.cs_n    <= 1'b0;
vif.drv_cb.wr_n    <= 1'b0;
repeat (t.pulse_cycles) @(vif.drv_cb);   // C2
vif.drv_cb.wr_n    <= 1'b1;
""", size=12, title="bus_driver.svh (simplified)")
bullets(s, L, TOP + Inches(2.85), Inches(6.0), Inches(2.3), [
    "**bus_driver** gets bus_txn objects from a mailbox and toggles CS, RD, WR, address and data",
    "Holds each strobe 2 to 4 system clocks (C2), never RD and WR together (C3)",
], size=15, gap=8)
bullets(s, L + Inches(6.4), TOP, Inches(5.7), Inches(5), [
    "**cnt_driver** makes the three counter clocks and drives the three gates",
    "**free_run(mask)** and **stop(mask)** start and stop any counter clocks",
    "**set_gate()** enforces C7: a gate level change waits for CLK low, and if the old level "
    "was never seen at a CLK rise, it ticks one CLK first",
    "**set_gate_raw()** skips the rule, used only by the defect tests that need illegal timing",
], size=15, gap=10)
notes(s, """
There are two drivers. The bus driver takes transactions from a mailbox and wiggles the bus
pins, holding each strobe two to four clocks and never asserting read and write together.
The counter driver owns the three counter clocks and gates. Its set_gate method enforces rule
C7: the gate only changes while the counter clock is low, and every level is held across at
least one rising edge, so the RTL and the model see the same gate. A raw version skips the
rule; only the defect tests use it, because they deliberately use timing the RTL mishandles.
""")

# ================================================================= 18 monitors
s = new_slide("Monitors: pins only")
bullets(s, L, TOP, Inches(5.9), Inches(5), [
    "**bus_monitor** watches CS, RD, WR and rebuilds each access as a bus_txn, including the "
    "data the DUT drove on a read",
    "**out_monitor** reports every counter CLK edge as an event: counter, rising or falling, "
    "OUT level, GATE level, gate rising edge",
    "It also reports gate pulses, for gate pulse-width coverage",
    "Neither monitor looks inside the RTL, so the scoreboard checks only what a real system "
    "would see",
], size=16, gap=12)
code(s, L + Inches(6.3), TOP, Inches(5.8), Inches(2.9), """
typedef struct {
    int  counter;      // 0, 1, 2
    bit  rising;       // CLK edge direction
    bit  out;          // OUT level
    bit  gate;         // GATE level
    bit  gate_rose;    // GATE edge seen
    bit  is_pulse;     // a gate pulse event
    bit  pulse_saw_rise, pulse_saw_fall;
} cnt_evt_t;
""", size=12, title="pit_pkg.sv: the OUT monitor event")
callout(s, L + Inches(6.3), TOP + Inches(3.15), Inches(5.8), Inches(1.8), "Two mailboxes into "
        "the scoreboard", "bus_monitor -> bus transactions;  out_monitor -> counter events. The "
        "scoreboard reads both every system clock.", fill=TEAL_LIGHT, color=TEAL, size=14)
notes(s, """
The monitors only look at pins. The bus monitor rebuilds each bus access, including the byte
the DUT returned on a read. The output monitor turns every counter clock edge into an event:
which counter, which edge, the OUT level and the gate level. Because the monitors don't look
inside the RTL, the scoreboard checks only what a real system would see on the pins.
""")

# ================================================================= 19 reference model
s = new_slide("Reference model: written from the datasheet")
code(s, L, TOP, Inches(7.3), Inches(4.95), """
// p. 1-310: load on a rising then a falling edge.
// p. 1-316 tGS/tGH: gate sampled at the CLK rise.
function void clk_rise(bit gate_level);
    if (load_pending) load_armed = 1'b1;
    if (gate_level && !gate) trig_pending = 1'b1;
    gate = gate_level;
endfunction

function void clk_fall();
    case (mode)
    0, 4: if (load_armed) start_count();
          else if (running) begin
              if (mode == 4) out = 1'b1; // 1-CLK strobe
              if (gate) step_down();     // Fig. 6: low pauses
          end
    1, 5: if (trig && have_preset) start_count();
          else if (running) step_down();
    default:                             // modes 2, 3
          if (trig) count = preset;      // edge reloads
          else if (!gate) out = 1'b1;    // forces OUT high
          else if (mode == 2) step_mode2();
          else                step_mode3();
    endcase
endfunction
""", size=11, title="tb/model/pit_counter_model.svh (simplified)")
bullets(s, L + Inches(7.7), TOP, Inches(4.4), Inches(5), [
    "Plain class, **one instance per counter**, stepped on each counter CLK edge",
    "All 6 modes, binary and BCD",
    "Count kept as a number (1 to 65,536), turned into bits only on a read",
    "**Undefined reads are not guessed**: before the first load, or mid-load, per p. 1-310",
], size=15, gap=10)
notes(s, """
This is the core of the testbench: the reference model, a plain class with one instance per
counter, stepped on every counter clock edge. Each rule cites the datasheet page.
On the rising edge it samples the gate, following the datasheet's gate setup and hold timing.
On the falling edge it acts on the mode: modes 0 and 4 count while the gate is high, modes 1
and 5 start on a gate edge, modes 2 and 3 reload on a gate edge and force OUT high while the
gate is low.
Where the datasheet says a read gives invalid data, for example while a new count is still
loading, the model marks the read as not checkable instead of guessing.
""")

# ================================================================= 20 scoreboard
s = new_slide("Scoreboard: self-checking", kicker="Rubric: self-check")
code(s, L, TOP, Inches(7.0), Inches(2.85), """
// every counter CLK falling edge
m.clk_fall();
cov.sample_fall(model, e.counter);
if (m.supported()) begin
    checks++;
    if (e.out !== m.out)
        mismatch($sformatf(
          "cnt=%0d mode=%0d count=%0d OUT dut=%b model=%b",
          e.counter, m.mode, m.count, e.out, m.out));
end
""", size=12, title="tb/scoreboard.svh")
code(s, L, TOP + Inches(3.1), Inches(7.0), Inches(1.85), """
// every read the datasheet defines
check     = m.read_reliable();
predicted = m.read();
if (check && t.data !== predicted)
    mismatch(... "read dut=%02h model=%02h" ...);
""", size=12)
bullets(s, L + Inches(7.4), TOP, Inches(4.7), Inches(5), [
    "Compares **OUT on every counter CLK falling edge**, all 3 counters",
    "Compares **every read byte** whose value the datasheet defines",
    "Known-defect tests tag their mismatches, so the log says "
    "**KNOWN-FAIL D-00x reproduced**",
    "**+BREAK_MODEL** adds 1 to every model load: the run must fail, which proves the "
    "checker is live (85 mismatches)",
], size=15, gap=10)
notes(s, """
The scoreboard does two comparisons. On every counter clock falling edge it compares OUT from
the DUT with OUT from the model, for all three counters. And on every read it compares the
byte the DUT returned with the model's prediction, whenever the datasheet defines that value.
Two things make the results trustworthy. Tests for known defects tag their mismatches, so the
log says known-fail instead of a plain failure. And a plus-BREAK_MODEL switch deliberately
breaks the model; that run must fail, and it does, with 85 mismatches, so we know the checker
actually fires.
""")

# ================================================================= 21 assertions
s = new_slide("SystemVerilog assertions: 16 checks bound to the RTL")
table(s, L, TOP, Inches(6.4), [
    ["Bound to", "Assertion checks"],
    ["KF8253 (bus)", "RD/WR never overlap; read at control address is a no-op; CS high "
                     "blocks access; idle is a no-op; SC=11 reaches no counter"],
    ["Each counter", "Reset state; control regs change only on own control word; latch keeps "
                     "the mode; mode 0 OUT low before TC; modes 1, 5 start only on a gate "
                     "edge; mode 2 low 1 CLK, gate low forces high; mode 3 half-period "
                     "length; modes 4, 5 one-CLK strobe"],
], col_w=[1.6, 4.8], size=13, row_h=0.5)
code(s, L + Inches(6.8), TOP, Inches(5.3), Inches(3.0), """
// R26, R27: an undisturbed mode 3 half
// period has the datasheet length
a_m3_duration: assert property (
  @(negedge clock) disable iff (reset)
  (mode3 && toggle_seen && clean_q
         && !disturbed)
    |-> (edges_q == half_expected)
) else $error("[SVA] a_m3_duration");
""", size=11, title="tb/sva/pit_assertions.sv")
bullets(s, L + Inches(6.8), TOP + Inches(3.25), Inches(5.3), Inches(2), [
    "Attached with **bind**, the RTL is never edited",
    "Each one shown to fire when its check is inverted",
    "Caught 3 of the 10 injected bugs on their own",
], size=14, gap=6)
notes(s, """
On top of the scoreboard there are 16 assertions, attached with bind so the RTL stays
untouched. Five check the bus at the top level, and eleven are bound to every counter
instance and check the timing of each mode, for example that the mode 3 half period has the
right length, or that the mode 4 strobe lasts exactly one clock.
Some read internal RTL signals because terminal count only exists inside the RTL, but the
expected behaviour still comes from the datasheet. They're independent of the model, so they
also catch a model mistake. They caught three of the ten injected bugs on their own.
""")

# ================================================================= 22 coverage definition
s = new_slide("Functional coverage: 12 covergroups", kicker="Rubric: coverage definition")
table(s, L, TOP, Inches(6.6), [
    ["Covergroup", "What it measures"],
    ["cg_ctrl", "Control word fields, illegal select"],
    ["cg_cfg", "Counter x mode x BCD x RL (108 cells)"],
    ["cg_load", "Count class, parity, load timing, CLK phase"],
    ["cg_gate", "Gate events by mode"],
    ["cg_gate_m3", "Gate low inside a mode 3 period"],
    ["cg_pulse", "Gate pulse width"],
    ["cg_read", "Read kind and timing"],
    ["cg_bus", "Address by direction"],
    ["cg_rewrite / cg_order", "Reprogramming, programming order"],
    ["cg_active / cg_bcd", "Counters active together, BCD borrows"],
], col_w=[2.3, 4.3], size=13, row_h=0.42)
code(s, L + Inches(7.0), TOP, Inches(5.1), Inches(2.7), """
covergroup cg_cfg with function sample(
        int cnt, int mode, bit bcd, bit [1:0] rl);
  cp_cnt:  coverpoint cnt  { bins c[] = {[0:2]}; }
  cp_mode: coverpoint mode { bins m[] = {[0:5]}; }
  cp_bcd:  coverpoint bcd;
  cp_rl:   coverpoint rl {
             bins lsb = {1}; bins msb = {2};
             bins lsb_msb = {3}; }
  cx_mode_bcd_rl: cross cp_cnt, cp_mode,
                        cp_bcd, cp_rl;
endgroup
""", size=10, title="tb/pit_cov.svh")
callout(s, L + Inches(7.0), TOP + Inches(2.95), Inches(5.1), Inches(2.0), "Sampled from observed "
        "traffic", "The scoreboard samples coverage with the model state at each event, so a bin "
        "counts only if it really happened on the pins, not because a test meant it to.",
        fill=TEAL_LIGHT, color=TEAL, size=13)
notes(s, """
Functional coverage is twelve covergroups that implement the coverage plan. For example cg_cfg
crosses counter, mode, BCD and load format: 108 cells, all of which must be hit. cg_load covers
count classes like zero, one, two and the maximum, and when a load happens relative to
terminal count.
Coverage is sampled by the scoreboard from what the monitors actually saw, never from what a
test intended, so a bin only counts if it really happened.
""")

# ================================================================= 23 tests
s = new_slide("Tests: smoke, directed and random")
cols = [
    ("t_smoke", "5 scenarios", ["Modes 0, 2, 3", "All three RL formats", "Latch command",
                                "Quick sanity run"]),
    ("t_directed", "29 scenarios", ["24 that should pass, e.g. full 65,536-CLK period, all "
                                    "108 configs, CS high blocks access",
                                    "5 that reproduce the known defects"]),
    ("t_random", "800 steps x 5 seeds", ["All modes, RL, BCD, 3 counters together",
                                         "Loads, reloads, latches, reads, gate changes",
                                         "Legal and away from known defects"]),
]
for i, (name, cnt, pts) in enumerate(cols):
    x = L + Inches(4.1) * i
    box(s, x, TOP, Inches(3.85), Inches(4.4), fill=WHITE, line=BORDER,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.05
    box(s, x, TOP, Inches(3.85), Inches(1.1), fill=TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE
        ).adjustments[0] = 0.1
    text(s, x, TOP + Inches(0.1), Inches(3.85), Inches(0.5), name, size=22, color=WHITE,
         bold=True, align=PP_ALIGN.CENTER, name=MONO)
    text(s, x, TOP + Inches(0.6), Inches(3.85), Inches(0.4), cnt, size=15,
         color=RGBColor(0xC8, 0xE6, 0xDA), align=PP_ALIGN.CENTER)
    bullets(s, x + Inches(0.1), TOP + Inches(1.3), Inches(3.65), Inches(3), pts, size=14, gap=8)
text(s, L, TOP + Inches(4.6), CW, Inches(0.6), "Plus t_bus_decode (address range checks) and "
     "+BREAK_MODEL (proves the scoreboard fires). 14 runs in total.", size=14, color=MUTED)
notes(s, """
There are three layers of tests. t_smoke is five quick scenarios. t_directed has 29 scenarios:
24 that should pass, each one aimed at something random stimulus won't reach on its own, like
a full 65,536-clock period or all 108 configurations, plus five that reproduce the known RTL
defects. t_random runs 800 random steps per seed with five seeds.
With the bus decode test and the break-model run, the regression is 14 runs.
""")

# ================================================================= 24 known defects
s = new_slide("Handling known defects without hiding them")
node(s, L, TOP + Inches(0.3), Inches(3.4), Inches(1.4), "Defect found", fill=AMBER_LIGHT,
     line=AMBER, sub="e.g. D-001")
node(s, L + Inches(4.3), TOP - Inches(0.1), Inches(3.6), Inches(1.0), "Own directed test",
     sub="expected result: KNOWN-FAIL")
node(s, L + Inches(4.3), TOP + Inches(1.1), Inches(3.6), Inches(1.0), "Random test steers "
     "around it", sub="e.g. writes only while CLK is low")
node(s, L + Inches(8.7), TOP - Inches(0.1), Inches(3.4), Inches(1.0), "Defect stays visible",
     fill=TEAL_LIGHT)
node(s, L + Inches(8.7), TOP + Inches(1.1), Inches(3.4), Inches(1.0), "Random failure = new "
     "bug", fill=TEAL_LIGHT)
arrow(s, L + Inches(3.4), TOP + Inches(1.0), L + Inches(4.3), TOP + Inches(0.4))
arrow(s, L + Inches(3.4), TOP + Inches(1.0), L + Inches(4.3), TOP + Inches(1.6))
arrow(s, L + Inches(7.9), TOP + Inches(0.4), L + Inches(8.7), TOP + Inches(0.4))
arrow(s, L + Inches(7.9), TOP + Inches(1.6), L + Inches(8.7), TOP + Inches(1.6))
code(s, L, TOP + Inches(2.6), CW, Inches(1.5), """
t_mode0_after_tc      [TEST] KNOWN-FAIL D-001 reproduced  [SB] checks=14 mismatches=2 sva_errors=0
t_gate_high_at_start  [TEST] KNOWN-FAIL D-005 reproduced  [SB] checks=6 mismatches=3 sva_errors=1
""", size=13, title="regression log")
text(s, L, TOP + Inches(4.3), CW, Inches(0.8), "If the RTL is fixed, the defect test reports "
     "NOT-REPRODUCED, so the result changes and someone looks at it.", size=15, color=TEAL,
     bold=True)
notes(s, """
Once I found an RTL defect, I had a problem: random tests would keep hitting it and fail, which
hides any new bug behind the old one. So each defect gets its own directed test whose expected
result is KNOWN-FAIL with that defect ID, and the random stimulus steers around the exact
condition. The defect stays visible in every regression, and any random failure means
something new. If someone fixes the RTL, the defect test reports NOT-REPRODUCED, so the
change gets noticed.
""")

# ================================================================= 25 tool flow
s = new_slide("Tool flow")
table(s, L, TOP, Inches(7.2), [
    ["Tool", "Used for"],
    ["Synopsys VCS X-2025.06 (EDA Playground)", "Sign-off simulation, code and functional "
                                                "coverage, urg merge"],
    ["Verilator 5.020 (WSL)", "Lint of RTL and assertions, model cross-check before VCS"],
    ["run.bash", "14-run regression, prints uncovered bins, lines, toggles"],
    ["run_mutants.bash", "Bug-injection study"],
    ["make_eda_bundle.py", "Rebuilds every EDA file from the git repo"],
], col_w=[3.0, 4.2], size=13, row_h=0.62)
bullets(s, L + Inches(7.6), TOP, Inches(4.5), Inches(5), [
    "Every result comes from a script and a saved log in **results/**",
    "Git repo with feature branches; logs dated",
    "Before the first VCS run, a Verilator harness made **~260,000 OUT comparisons** over 6 "
    "seeds",
    "That cross-check found **2 model errors** early (gate sampling, undefined reads)",
], size=15, gap=10)
notes(s, """
All sign-off results come from Synopsys VCS on EDA Playground. Since every EDA run is a manual
round trip, I also used Verilator locally: it can't run class-based testbenches, but I used it
for lint and for a small pin-level harness that cross-checked the reference model against the
DUT, about 260,000 comparisons, before the first VCS run. That caught two mistakes in my own
model early. Everything is scripted and every result has a saved, dated log in the repo.
""")

# ================================================================= 26 regression
s = new_slide("Regression results (Synopsys VCS)")
table(s, L, TOP, Inches(8.2), [
    ["Run", "Result", "Scoreboard checks", "SVA failures"],
    ["t_smoke", "PASS", "251", "0"],
    ["t_bus_decode", "PASS", "own range checks", "0"],
    ["t_directed (24 scenarios)", "PASS", "76,604", "0"],
    ["t_random, seeds 1 to 5", "PASS (all 5)", "47,385", "0"],
    ["5 known-defect tests", "KNOWN-FAIL (all 5)", "80", "1 (expected, D-005)"],
    ["+BREAK_MODEL", "FAIL, as intended", "251 (85 mismatches)", "0"],
], col_w=[2.6, 1.9, 2.1, 1.6], size=14, row_h=0.55,
    highlight={5: AMBER_LIGHT, 6: RED_LIGHT})
stat(s, L + Inches(8.6), TOP, Inches(3.5), Inches(1.8), "14 / 14", "runs give the expected "
     "result")
stat(s, L + Inches(8.6), TOP + Inches(2.05), Inches(3.5), Inches(1.8), "~124,000", "scoreboard "
     "checks, 0 unexplained mismatches")
text(s, L, TOP + Inches(4.2), Inches(8.2), Inches(0.6), "Log: "
     "results/eda_regression_2026-11-21_closure.log", size=12, color=MUTED, name=MONO)
notes(s, """
Here is the final regression on VCS. All fourteen runs give the expected result. The passing
runs made about 124,000 scoreboard comparisons with no mismatch. The five defect tests all
report KNOWN-FAIL with their defect reproduced, and D-005 also fires one assertion, which is
expected. And the break-model run fails with 85 mismatches, which proves the comparison is
live and the passes are real.
""")

# ================================================================= 27 console
s = new_slide("Console output", kicker="Rubric: results")
code(s, L, TOP, CW, Inches(4.95), """
==================== regression
t_smoke               [TEST] PASS                               [SB] checks=251 mismatches=0 sva_errors=0
t_bus_decode          [TEST] PASS                               [SB] checks=0 mismatches=0 sva_errors=0
t_directed            [TEST] PASS                               [SB] checks=76604 mismatches=0 sva_errors=0
t_random_s1           [TEST] PASS                               [SB] checks=9111 mismatches=0 sva_errors=0
t_random_s2           [TEST] PASS                               [SB] checks=9929 mismatches=0 sva_errors=0
t_random_s3           [TEST] PASS                               [SB] checks=9917 mismatches=0 sva_errors=0
t_random_s4           [TEST] PASS                               [SB] checks=9442 mismatches=0 sva_errors=0
t_random_s5           [TEST] PASS                               [SB] checks=8986 mismatches=0 sva_errors=0
t_mode0_after_tc      [TEST] KNOWN-FAIL D-001 reproduced        [SB] checks=14 mismatches=2 sva_errors=0
t_mode3_gate          [TEST] KNOWN-FAIL D-002 reproduced        [SB] checks=23 mismatches=8 sva_errors=0
t_load_clk_phase      [TEST] KNOWN-FAIL D-003 reproduced        [SB] checks=17 mismatches=1 sva_errors=0
t_gate_min_pulse      [TEST] KNOWN-FAIL D-004 reproduced        [SB] checks=20 mismatches=3 sva_errors=0
t_gate_high_at_start  [TEST] KNOWN-FAIL D-005 reproduced        [SB] checks=6 mismatches=3 sva_errors=1
break_model           [TEST] FAIL errors=85                     [SB] checks=251 mismatches=85 sva_errors=0
==================== merged coverage (urg, 14 tests)
SCORE  LINE   COND   TOGGLE BRANCH ASSERT GROUP
98.02  96.45  97.45  98.52  95.68  100.00 100.00
""", size=11, title="results/eda_regression_2026-11-21_closure.log  (Synopsys VCS X-2025.06-SP1 on EDA "
                    "Playground)")
notes(s, """
This is what the regression output looks like: one line per run with the result, the number
of scoreboard checks and mismatches, and the assertion error count, followed by the merged
coverage summary. Every line here comes straight from the saved VCS log.
""")

# ================================================================= 28 waveform 1
s = new_slide("Waveform: modes 0, 2 and 3 (t_smoke)", kicker="Rubric: simulation waveform")
IMG = ROOT / "docs" / "presentation" / "img"
text(s, L, TOP - Inches(0.05), CW, Inches(0.35), "Mode 0 (count 5), then mode 2 (counts 4 and 3): "
     "0 to 5.2 µs", size=13, color=TEAL, bold=True)
s.shapes.add_picture(str(IMG / "wave_mode0_mode2.png"), L, TOP + Inches(0.3), width=CW)
text(s, L, TOP + Inches(2.15), Inches(7.4), Inches(0.35), "Mode 3 (count 6): square wave", size=13,
     color=TEAL, bold=True)
s.shapes.add_picture(str(IMG / "wave_mode3.png"), L, TOP + Inches(2.5), width=Inches(12.1 * 739 / 1222))
bullets(s, L + Inches(7.65), TOP + Inches(2.4), Inches(4.45), Inches(2.6), [
    "**Mode 0**: OUT low after the write, high at terminal count",
    "**Mode 2**: OUT low for one CLK each period",
    "**Mode 3**: OUT high 3 CLKs, low 3 CLKs (N = 6)",
    "Scoreboard compared every OUT edge: 251 checks, 0 mismatches",
], size=13, gap=6)
text(s, L, TOP + Inches(4.85), CW, Inches(0.3), "EPWave, Synopsys VCS on EDA Playground, run_wave.bash "
     "with TEST=t_smoke. Signals: counter 0 pins and internal count.", size=10, color=MUTED, italic=True)
notes(s, """
This is the smoke test on counter 0, captured in EPWave. The write_enable_n pulses are the CPU
writing the control word and the count; select_mode and count_preset show what was loaded.
Top: mode 0 with a count of 5. OUT goes low on the write and goes high when the count reaches
terminal count. Then mode 2: OUT dips low for exactly one counter clock each period.
Bottom: mode 3 with a count of 6. OUT is a square wave, three clocks high and three clocks low.
The scoreboard compared every one of these OUT edges with the model: 251 checks, no mismatch.
""")

# ================================================================= 29 waveform 2
s = new_slide("Waveform: defect D-001 in mode 0", kicker="Rubric: simulation waveform")
text(s, L, TOP - Inches(0.05), CW, Inches(0.35), "t_mode0_after_tc: mode 0, count 3, 12 counter clocks",
     size=13, color=TEAL, bold=True)
s.shapes.add_picture(str(IMG / "wave_d001.png"), L, TOP + Inches(0.3), width=CW)
scale = 12.1 / 1674
tag = box(s, L + Inches(1000 * scale), TOP + Inches(0.3 + 113 * scale), Inches(3.6), Inches(0.24),
          fill=RGBColor(0x00, 0x00, 0x00))
text(s, L + Inches(1000 * scale), TOP + Inches(0.3 + 111 * scale), Inches(3.6), Inches(0.26),
     "<- stays at 0 (datasheet: 65535, 65534, ...)", size=11,
     color=RGBColor(0xFB, 0xBF, 0x24), bold=True)
callout(s, L, TOP + Inches(2.15), Inches(5.9), Inches(1.75), "Datasheet, p. 1-310",
        "Mode 0: after terminal count, OUT goes high and \"the counter continues to decrement\". "
        "After 12 clocks a read should return FFF8.", fill=TEAL_LIGHT, color=TEAL, size=14)
callout(s, L + Inches(6.2), TOP + Inches(2.15), Inches(5.9), Inches(1.75), "KF8253 RTL",
        "OUT goes high correctly, but the count stops at 0 and a read returns 0000. "
        "RTL: KF8253_Counter.sv lines 302-303.", size=14)
code(s, L, TOP + Inches(4.1), CW, Inches(0.55), """
t_mode0_after_tc      [TEST] KNOWN-FAIL D-001 reproduced        [SB] checks=14 mismatches=2 sva_errors=0
""", size=12)
notes(s, """
This is the first defect, in EPWave. The CPU writes the control word for mode 0 and then a count
of 3. The count loads and goes 3, 2, 1, 0, and OUT goes high at terminal count. That part is
correct.
But look at the count after that: it stays at 0 while the counter clock keeps running. The
datasheet, page 1-310, says the counter continues to decrement after terminal count, so it
should wrap to 65535, 65534 and so on, and a read after 12 clocks should return FFF8. The RTL
returns 0000. The scoreboard flags it, and the test reports KNOWN-FAIL D-001.
""")

# ================================================================= 30 coverage results
s = new_slide("Coverage results", kicker="Rubric: coverage >= 90%")
cd = CategoryChartData()
cd.categories = ["Functional", "Assertion", "Counter line", "Counter cond.", "Counter toggle",
                 "Counter branch"]
cd.add_series("First regression", (95.91, 100.0, 97.84, 98.79, 96.32, 96.62))
cd.add_series("After closure", (100.0, 100.0, 98.28, 99.39, 98.77, 97.30))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, L, TOP, Inches(7.8), Inches(4.95), cd)
ch = gf.chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(12)
ch.value_axis.minimum_scale = 90
ch.value_axis.maximum_scale = 100
ch.value_axis.has_major_gridlines = True
ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xE5, 0xE7, 0xEB)
ch.value_axis.tick_labels.font.size = Pt(11)
ch.category_axis.tick_labels.font.size = Pt(11)
for i, col in enumerate([RGBColor(0x9C, 0xA3, 0xAF), TEAL]):
    ser = ch.plots[0].series[i]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
plot = ch.plots[0]
plot.has_data_labels = True
plot.data_labels.font.size = Pt(9)
plot.data_labels.number_format = "0.0"
plot.data_labels.number_format_is_linked = False
plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
table(s, L + Inches(8.2), TOP, Inches(3.9), [
    ["Module", "Line / Cond / Toggle / Branch"],
    ["KF8253", "100 / - / 100 / 100"],
    ["Control_Logic", "100 / 100 / 97.4 / 100"],
    ["Counter", "98.3 / 99.4 / 98.8 / 97.3"],
], col_w=[1.5, 2.4], size=12, row_h=0.5)
callout(s, L + Inches(8.2), TOP + Inches(2.3), Inches(3.9), Inches(2.6), "100% functional",
        "All 12 covergroups closed. Every code-coverage hole left is unreachable, with a "
        "written reason (8 waivers).", fill=TEAL_LIGHT, color=TEAL, size=14)
notes(s, """
The course target was at least 90 percent functional coverage. This project reaches 100
percent functional and 100 percent assertion coverage. The first full regression was at about
96 percent functional; I'll show on the next slide how the gap was closed.
Code coverage is above 97 percent in every category, and every remaining item is code no input
can reach, each with a written reason.
""")

# ================================================================= 31 closure
s = new_slide("Coverage closure: holes pointed at testbench bugs")
callout(s, L, TOP, Inches(5.9), Inches(2.0), "Hole 1: a stimulus bug", "The count distribution "
        "used := (weight per value). 1,700 large values buried N=1 and N=2. Switching to :/ "
        "fixed it and doubled the scoreboard checks per random run.", size=14)
callout(s, L, TOP + Inches(2.25), Inches(5.9), Inches(2.0), "Hole 2: a coverage-model flaw",
        "An LSB-only reload was always classed as a partial reload, so it could never count "
        "as a load at terminal count. Partial reload became its own coverpoint.", size=14)
text(s, L, TOP + Inches(4.45), Inches(5.9), Inches(0.6), "The rest: 5 new directed scenarios.",
     size=15, color=TEAL, bold=True)
table(s, L + Inches(6.3), TOP, Inches(5.8), [
    ["Waiver", "Why it can never be reached"],
    ["W1 to W4", "default branches of fully decoded case statements"],
    ["W5", "Condition masked by the branch before it"],
    ["W6", "Decrement bit 16: a decrement never sets it"],
    ["W7", "stable_address[2]: 3-bit reg fed by a 2-bit address"],
    ["W8", "Gate pulse with no CLK edge: illegal per tGS/tGH"],
], col_w=[1.3, 4.5], size=13, row_h=0.62)
text(s, L + Inches(6.3), TOP + Inches(3.9), Inches(5.8), Inches(1), "None affects behaviour. "
     "Full list: results/coverage/coverage_closure.md", size=13, color=MUTED)
notes(s, """
The interesting part of closure is what the holes told me. Two were bugs in my own testbench,
not missing tests. First, the colon-equals distribution bug I mentioned: small counts almost
never happened. Second, a flaw in how I classified loads in the coverage model. The rest
needed five new directed scenarios.
Eight items stay uncovered and are waived. These are not the datasheet gaps; they are pieces
of RTL code no input can reach, like default branches of case statements that already list
every value.
""")

# ================================================================= 32 defects
s = new_slide("Findings: 5 RTL defects against the datasheet")
table(s, L, TOP, CW, [
    ["ID", "Datasheet rule", "What the RTL does", "Test"],
    ["D-001", "Mode 0: counter keeps decrementing after terminal count (p. 1-310)",
     "Count stops at 0; read gives 0000, not FFF8", "t_mode0_after_tc"],
    ["D-002", "Mode 3: gate rising edge starts a full count (Fig. 6)",
     "Gate low then high at count 2: OUT goes low at once, skipping the high half",
     "t_mode3_gate"],
    ["D-003", "Count loads after a CLK rising then falling edge (p. 1-310)",
     "Write ending with CLK high loads one CLK early", "t_load_clk_phase"],
    ["D-004", "Gate pulse meeting tGW, tGS, tGH is recognised (p. 1-316)",
     "160 ns mode 1 trigger pulse around the CLK rise is missed", "t_gate_min_pulse"],
    ["D-005", "Modes 1, 5 react only to a gate rising edge (pp. 1-310, 1-311)",
     "Gate high since reset, no CLK before load: mode 1 fires with no edge",
     "t_gate_high_at_start"],
], col_w=[0.9, 4.4, 4.4, 2.4], size=13, row_h=0.72)
text(s, L, TOP + Inches(4.5), CW, Inches(0.6), "Each found on Verilator, reproduced on VCS, and "
     "logged with datasheet page and RTL line (docs/defect_log.md). Each test has a passing "
     "control case.", size=14, color=TEAL, bold=True)
notes(s, """
These are the five places where the RTL disagrees with the datasheet. Each one quotes the
datasheet rule, shows what the RTL does instead, and has its own test. D-001 we saw in the
waveform. D-002 is a mode 3 gate case. D-003 is a load that happens one clock early depending
on the clock level when the write ends. D-004 and D-005 are gate timing cases: a legal short
trigger pulse is missed, and a gate that was high since reset is treated as a rising edge.
Each defect test also has a control case that passes, which pins the defect to the exact
condition. All five reproduce on both simulators.
""")

# ================================================================= 33 ambiguities
s = new_slide("Datasheet gaps: 9 ambiguities (A-001 to A-009)")
bullets(s, L, TOP, Inches(6.3), Inches(5), [
    "Places where the datasheet doesn't say what should happen, so the RTL **can't be wrong**",
    "Not counted as defects; each has a written decision",
    "Examples:",
    ("A-001: state after reset (the 8253 has no reset pin)", 1),
    ("A-004: BCD counts with digits A to F", 1),
    ("A-008: RD and WR low together", 1),
    ("A-009: the RTL adds a system clock the chip doesn't have", 1),
], size=16, gap=8)
table(s, L + Inches(6.7), TOP, Inches(5.4), [
    ["Decision type", "Used for"],
    ["Avoid in random stimulus", "Illegal or undefined inputs (A-004, A-008)"],
    ["Record RTL behaviour in a directed test", "Edge cases (A-003, A-005, A-006)"],
    ["Accept as an RTL design choice", "RTL-only features (A-001, A-002, A-009)"],
], col_w=[2.5, 2.9], size=13, row_h=0.75)
notes(s, """
Separate from the defects, I logged nine places where the datasheet is silent or ambiguous.
Because there's no rule, the RTL can't be wrong there, so I don't count them as defects. For
each one I recorded a decision: keep it out of random stimulus, record what the RTL does in a
directed test, or accept it as an RTL design choice, for example the reset pin the real chip
doesn't have. The full list is in the report appendix.
""")

# ================================================================= 34 fault injection
s = new_slide("Measuring the testbench: 10 injected bugs")
rows = [
    ["ID", "Injected bug", "smoke", "directed", "rand 1", "rand 2", "Caught by"],
    ["M1", "Mode 2 OUT low at count 2, not 1", "✓", "✓", "✓", "✓", "Scoreboard"],
    ["M2", "Mode 3 odd count low half off", "✓", "✓", "✓", "✓", "SB + a_m3_duration"],
    ["M3", "BCD units digit borrows to 8, not 9", "", "✓", "✓", "✓", "SB + a_m3_duration"],
    ["M4", "Latch command ignored", "✓", "✓", "✓", "✓", "Scoreboard (reads)"],
    ["M5", "Two-byte read MSB first", "✓", "✓", "✓", "✓", "Scoreboard (reads)"],
    ["M6", "Counter 1 writes go to address 2", "✓", "✓", "✓", "✓", "Scoreboard"],
    ["M7", "Count 0 means 0, not 65,536", "", "✓", "", "", "Scoreboard (t_bcd_borrow)"],
    ["M8", "Mode 1 can't retrigger while OUT low", "", "✓", "✓", "✓", "Scoreboard"],
    ["M9", "Mode 4 strobe stays low", "", "✓", "✓", "✓", "SB + a_m4_strobe_one_clk"],
    ["M10", "Mode 0 gate low no longer pauses", "", "✓", "✓", "✓", "Scoreboard"],
]
table(s, L, TOP, Inches(9.3), rows, col_w=[0.6, 3.4, 0.75, 0.9, 0.8, 0.8, 2.05], size=12,
      row_h=0.42)
stat(s, L + Inches(9.6), TOP, Inches(2.5), Inches(1.6), "10 / 10", "bugs caught")
bullets(s, L + Inches(9.6), TOP + Inches(1.8), Inches(2.5), Inches(3), [
    "One-line edits to a copy of the RTL",
    "Unmodified design passed all 4 runs",
    "Script checks each edit landed",
], size=13, gap=6)
notes(s, """
Coverage says the stimulus reached everything. To check that the testbench would actually
notice a bug, I injected ten single-line bugs into a copy of the RTL, one at a time, and ran
smoke, directed and two random seeds against each. Each bug is a plausible slip: a wrong
constant, a flipped condition, a wrong address decode.
All ten were caught. The unmodified design passed every run, so these are real detections.
The script also checks that each edit landed on the intended line, so a stale line number
can't silently test the unmodified design.
""")

# ================================================================= 35 what it shows
s = new_slide("What the bug-injection study shows")
stat(s, L, TOP, Inches(2.8), Inches(1.9), "10 / 10", "caught by directed tests")
stat(s, L + Inches(3.1), TOP, Inches(2.8), Inches(1.9), "9 / 10", "caught by each random seed")
stat(s, L + Inches(6.2), TOP, Inches(2.8), Inches(1.9), "5 / 10", "caught by smoke tests alone",
     color=AMBER)
stat(s, L + Inches(9.3), TOP, Inches(2.8), Inches(1.9), "3 / 10", "also caught by assertions")
bullets(s, L, TOP + Inches(2.3), CW, Inches(3), [
    "**Smoke tests are not enough**: they miss half the bugs, so the regression doesn't stop "
    "there.",
    "**M7 (count 0) is caught only by directed tests.** Random stimulus never loads 0 (a full "
    "period is too long). The coverage bin **zero** is what forced those tests to exist.",
    "**Assertions are an independent check**: for M2, M3 and M9 a failure doesn't depend on the "
    "model being right.",
], size=16, gap=12)
notes(s, """
Three lessons. First, the smoke tests catch only half the bugs, which is why the full
regression matters. Second, M7, where a count of zero means zero instead of the maximum, is
caught only by the directed tests, because random stimulus never loads zero, a full period is
too long. And the only reason those directed tests exist is the zero bin in my coverage plan.
So coverage and bug injection support each other. Third, assertions caught three bugs on
their own, so for those cases detection doesn't depend on my model being correct.
""")

# ================================================================= 36 coverage vs mutation
s = new_slide("Coverage and bug injection measure different things")
for i, (t, b, f, c) in enumerate([
    ("Coverage closure found", "Two bugs in my own testbench: the := distribution and the "
     "partial-reload coverpoint. Bug injection would not have shown them, since every bug was "
     "still caught.", TEAL_LIGHT, TEAL),
    ("Bug injection found", "Which test layer catches which kind of bug: smoke misses half, and "
     "one bug class depends on a single directed scenario. Coverage cannot show that.",
     AMBER_LIGHT, AMBER),
]):
    callout(s, L + Inches(6.15) * i, TOP, Inches(5.95), Inches(2.6), t, b, fill=f, color=c,
            size=16)
text(s, L, TOP + Inches(3.0), CW, Inches(1.5), ["Using both gives a stronger sign-off than "
     "either alone.", "A coverage bin that only a directed test can reach marks a place where "
     "deleting that test would let a class of bug through."], size=18, color=TEXT)
notes(s, """
This is the main takeaway. The two metrics found different weaknesses. Coverage closure found
two bugs in my testbench that bug injection never would have, because all ten injected bugs
were still caught. Bug injection showed which test layer catches which kind of bug, which
coverage can't tell you. Together they give a stronger sign-off than either one alone.
""")

# ================================================================= 37 rubric map
s = new_slide("Course rubric checklist")
table(s, L, TOP, CW, [
    ["Rubric item", "In this project", "Slide"],
    ["Clock generation", "100 MHz system clock + 3 counter clocks from cnt_driver", "13"],
    ["Reset application", "Reset before every scenario, then primed CLKs", "13"],
    ["Random input generation", "bus_txn, count_stim, 800-step random test, 5 seeds", "15, 16"],
    ["Constraints on random inputs", "Datasheet constraints, C1 to C7, weighted counts", "10, 15, 16"],
    ["Applying inputs to the DUT", "bus_driver and cnt_driver through pit_if clocking blocks", "17"],
    ["Self-check of DUT outputs", "Scoreboard vs datasheet model, 16 assertions", "19 to 21"],
    ["Functional coverage definition", "12 covergroups, 108-cell configuration cross", "22"],
    ["Coverage >= 90%", "100% functional, 100% assertion, code > 97%", "30, 31"],
    ["Simulation waveform", "EPWave captures", "28, 29"],
], col_w=[3.2, 7.6, 1.3], size=14, row_h=0.47)
notes(s, """
For reference, this maps the course rubric to the slides. Every item is covered, and the
project goes beyond it with the datasheet-based model, the defect findings and the
bug-injection study.
""")

# ================================================================= 38 limitations
s = new_slide("Limitations")
bullets(s, L, TOP, CW, Inches(5), [
    "**Small design** (810 lines). The method scales, but EDA Playground run time already "
    "limits bug injection to about 4 bugs per run.",
    "**10 bugs is a sample**, not an exhaustive mutation analysis. Mode 5 wasn't mutated (its "
    "output logic matches mode 4, which was).",
    "**Single author**: the model and the tests come from the same reading of the datasheet. "
    "The Verilator cross-check, defect control cases and +BREAK_MODEL reduce this risk.",
    "**White-box assertions** read RTL-internal signals, so they depend on the RTL's structure.",
    "**Ambiguity decisions** (A-001 to A-009) are my own and are listed for review.",
], size=17, gap=14)
notes(s, """
To be honest about the limits: the design is small, ten bugs is a sample rather than full
mutation analysis, and the biggest risk is that I wrote both the model and the tests, so one
misreading of the datasheet could affect both. The cross-check against the DUT, the control
cases and the break-model run reduce that risk but don't remove it.
""")

# ================================================================= 39 conclusion
s = new_slide("Conclusion and future work")
for i, (q, a) in enumerate([
    ("Q1", "100% functional coverage on VCS with a hand-built testbench and free tools"),
    ("Q2", "5 RTL defects found and reproduced; 9 datasheet gaps documented"),
    ("Q3", "10 of 10 injected bugs caught; coverage and bug injection complement each other"),
]):
    y = TOP + Inches(0.95) * i
    box(s, L, y, Inches(0.9), Inches(0.75), fill=TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, L, y + Inches(0.15), Inches(0.9), Inches(0.5), q, size=18, color=WHITE, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, L + Inches(1.1), y + Inches(0.12), Inches(6.0), Inches(0.7), a, size=16)
text(s, L + Inches(7.5), TOP - Inches(0.05), Inches(4.6), Inches(0.4), "Future work", size=20,
     color=TEAL, bold=True)
bullets(s, L + Inches(7.5), TOP + Inches(0.5), Inches(4.6), Inches(4.5), [
    "Report D-001 to D-005 to the KF8253 maintainer",
    "Port the environment to UVM and compare size and run time",
    "Larger tool-generated mutation set (e.g. Certitude)",
    "Formal property checking for the per-mode assertions",
    "Extend the model to the 8254 (read-back command)",
], size=15, gap=10)
notes(s, """
To answer the three questions: yes, a hand-built testbench on free tools reached full
functional coverage. The RTL has five real deviations from the datasheet, each reproduced. And
the testbench caught all ten injected bugs, with coverage and bug injection each finding
weaknesses the other couldn't.
For future work: report the defects upstream, port to UVM, run a larger tool-generated
mutation set, and add formal checking.
""")

# ================================================================= 40 thanks
slide_no += 1
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = TEAL
box(s, Inches(0.6), Inches(0.6), Inches(0.08), Inches(6.3), fill=AMBER)
text(s, Inches(1.0), Inches(2.4), Inches(11), Inches(1.2), "Thank you", size=54, color=WHITE,
     bold=True)
text(s, Inches(1.0), Inches(3.6), Inches(11), Inches(0.6), "Questions?", size=28,
     color=RGBColor(0xC8, 0xE6, 0xDA))
text(s, Inches(1.0), Inches(5.3), Inches(11), Inches(1.0),
     ["Dharini Patel  |  ENGR 895  |  San Francisco State University",
      "Coverage-Driven SystemVerilog Verification of the KF8253 Programmable Interval Timer"],
     size=15, color=WHITE)
notes(s, "Thank you. I'm happy to take questions.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print(f"wrote {OUT} ({len(prs.slides)} slides)")
