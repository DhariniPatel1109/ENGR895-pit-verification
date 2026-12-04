"""Build the final report: docs/report/KF8253_Final_Report.docx.

Text comes from docs/report/report_final.md (a small Markdown subset: # headings, paragraphs,
- and 1. lists, pipe tables, *Table ...* captions, ![caption](path|width_in) figures, **bold**,
*italic*, `code`). Placeholders [[TOC]], [[REQUIREMENTS]], [[SOURCES]] and [[REGRESSION_LOG]]
are filled from the repository, so the report always matches the code and logs.

Layout follows the author's ENGR 850 final report: Calibri, deep-blue headings, dark-blue
table headers, cover page, "Submitted by" page, table of contents, source listings appendix.

Run: python tools/make_report.py, then powershell tools/update_report.ps1 to fill the table
of contents and export the PDF through Word (or open the .docx in Word and press F9).
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "report" / "report_final.md"
OUT = ROOT / "docs" / "report" / "KF8253_Final_Report.docx"
# --preview <path>: same report without the long source listings, for a quick layout check
PREVIEW = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
if PREVIEW:
    OUT = Path(PREVIEW)

ACCENT = RGBColor(0x1F, 0x4E, 0x79)
GREY = RGBColor(0x59, 0x59, 0x59)
HDR_SHADE = "1F4E79"
CODE_SHADE = "F4F5F7"
BODY_W = 6.3  # inches between margins

TITLE_1 = "Coverage-Driven SystemVerilog Verification of the"
TITLE_2 = "KF8253 Programmable Interval Timer"

# ------------------------------------------------------------------ document setup
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = Inches(1.0)
sec.left_margin = sec.right_margin = Inches(1.1)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.font.size = Pt(11.5)
normal.paragraph_format.line_spacing = 1.3
normal.paragraph_format.space_after = Pt(8)


def style_heading(name, size, before, after):
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
    st.element.rPr.rFonts.set(qn("w:hAnsiTheme"), "")
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.italic = False
    st.font.color.rgb = ACCENT
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.keep_with_next = True


style_heading("Heading 1", 17, 18, 8)
style_heading("Heading 2", 13.5, 12, 4)
for name in ("List Bullet", "List Number"):
    doc.styles[name].paragraph_format.space_after = Pt(4)


# Children of w:pPr that must come after w:shd (and after w:pBdr) in the schema. Appending at
# the end instead makes Word report "unreadable content" and stall when run without a window.
_AFTER_SHD = ("w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
              "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
              "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
              "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
              "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
              "w:pPrChange")
_AFTER_TC_SHD = ("w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign",
                 "w:hideMark", "w:headers", "w:cellIns", "w:cellDel", "w:cellMerge", "w:tcPrChange")


def shade(el, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    if el.tag.endswith("}tc"):
        el.get_or_add_tcPr().insert_element_before(shd, *_AFTER_TC_SHD)
    else:
        el.get_or_add_pPr().insert_element_before(shd, *_AFTER_SHD)


def rule(par):
    """Bottom border on a paragraph, used as a horizontal line."""
    pbdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "8"), ("space", "6"), ("color", HDR_SHADE)):
        b.set(qn(f"w:{k}"), v)
    pbdr.append(b)
    par._p.get_or_add_pPr().insert_element_before(pbdr, "w:shd", *_AFTER_SHD)


def field(par, instr, size=None, color=None):
    run = par.add_run()
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    for tag, txt in (("begin", None), (None, instr), ("separate", None), (None, ""), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        elif txt == instr:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = instr
        else:
            el = OxmlElement("w:t")
            el.text = "Right-click and choose Update Field to build the table of contents." \
                if instr.startswith("TOC") else "1"
        run._r.append(el)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)")


def inline(par, text, size=None, bold=False, color=None):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**"):
            r = par.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith("`"):
            r = par.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt((size or 11.5) - 1.5)
        elif tok.startswith("*") and len(tok) > 2:
            r = par.add_run(tok[1:-1])
            r.italic = True
        else:
            r = par.add_run(tok)
        if size and not tok.startswith("`"):
            r.font.size = Pt(size)
        if bold:
            r.bold = True
        if color is not None:
            r.font.color.rgb = color


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    inline(p, text, size=10, color=GREY)
    for r in p.runs:
        r.italic = True


def table(rows, size=9.5):
    ncol = len(rows[0])
    plain = lambda t: re.sub(r"[*`]", "", t)
    # each column at least as wide as its longest word (so "ID" or "Lines" never wraps
    # letter by letter); the rest of the width goes out in proportion to the text length
    longest_word = [max(len(w) for r in rows for w in (plain(r[c]) if c < len(r) else "").split()
                        or [""]) for c in range(ncol)]
    min_w = [(0.075 * max(w, 2) + 0.2) * size / 9.5 for w in longest_word]
    text_len = [max(min(len(plain(r[c])) if c < len(r) else 0, 70) for r in rows)
                for c in range(ncol)]
    spare = max(BODY_W - sum(min_w), 0)
    extra = [max(t - w, 0) for t, w in zip(text_len, longest_word)]
    widths = [m + (spare * e / sum(extra) if sum(extra) else spare / ncol)
              for m, e in zip(min_w, extra)]
    widths = [x * BODY_W / sum(widths) for x in widths]
    t = doc.add_table(rows=0, cols=ncol)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for c in range(ncol):
            cell = cells[c]
            cell.width = Inches(widths[c])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.1
            txt = row[c] if c < len(row) else ""
            if i == 0:
                shade(cell._tc, HDR_SHADE)
                inline(p, txt, size=size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
            else:
                inline(p, txt, size=size)
    # rows never split across pages; header row repeats on each page
    for k, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trpr.append(cs)
        if k == 0:
            h = OxmlElement("w:tblHeader")
            h.set(qn("w:val"), "true")
            trpr.append(h)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def code_block(text, size=7.5):
    """One shaded paragraph per source line (a single huge paragraph makes Word crawl)."""
    st = doc.styles["Code"] if "Code" in [s.name for s in doc.styles] else None
    if st is None:
        from docx.enum.style import WD_STYLE_TYPE
        st = doc.styles.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
        st.font.name = "Consolas"
        st.font.size = Pt(size)
        st.paragraph_format.line_spacing = 1.0
        st.paragraph_format.space_after = Pt(0)
        st.paragraph_format.space_before = Pt(0)
        shade(st.element, CODE_SHADE)
    lines = text.expandtabs(4).rstrip("\n").split("\n")
    for ln in lines:
        p = doc.add_paragraph(ln, style=st)
        if size != 7.5:
            for r in p.runs:
                r.font.size = Pt(size)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


# ------------------------------------------------------------------ generated content
def requirements():
    plan = (ROOT / "docs" / "verification_plan.md").read_text(encoding="utf-8")
    body = plan.split("## 4. Requirements", 1)[1].split("## 5.", 1)[0]
    rows = [["ID", "Requirement", "Datasheet", "Checked by"]]
    for ln in body.splitlines():
        if ln.startswith("### "):
            rows.append(["", "**" + ln[4:].strip() + "**", "", ""])
        elif re.match(r"\| R\d+ ", ln):
            rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
    table(rows, size=8.5)
    caption(f"*Table A1. The {sum(1 for r in rows if r[0].startswith('R'))} requirements "
            "(`docs/verification_plan.md`, Section 4).*")


PURPOSE = {
    "KF8253_Definitions.svh": "Shared definitions (DUT, unmodified)",
    "KF8253_Control_Logic.sv": "Bus decode and write strobes (DUT, unmodified)",
    "KF8253_Counter.sv": "One counter, used three times (DUT, unmodified)",
    "KF8253.sv": "DUT top level (unmodified)",
    "tb_top.sv": "Top module: clock, DUT, test selection, waveform dump",
    "pit_if.sv": "Interface and clocking blocks",
    "pit_pkg.sv": "Package that includes every class",
    "bus_txn.svh": "Bus transaction and its constraints",
    "bus_driver.svh": "CPU bus driver and reset task",
    "bus_monitor.svh": "Bus monitor, rebuilds transactions from pins",
    "cnt_driver.svh": "Counter clocks and gates (rules C6, C7)",
    "out_monitor.svh": "Reports every counter clock edge",
    "pit_counter_model.svh": "Reference model from the datasheet",
    "pit_cov.svh": "The 12 covergroups",
    "scoreboard.svh": "Compares DUT and model, samples coverage",
    "pit_env.svh": "Environment and test base",
    "t_bus_decode.svh": "Address decode test",
    "t_smoke.svh": "Smoke test, 5 scenarios",
    "t_directed.svh": "Directed test, 29 scenarios",
    "t_random.svh": "Constrained-random test",
    "pit_assertions.sv": "The 16 assertions, bound to the RTL",
    "run.bash": "Regression script for EDA Playground",
    "run_mutants.bash": "Fault-injection script",
    "run_wave.bash": "Waveform script for EPWave",
}

EXCERPTS = [
    ("tb/tests/t_random.svh", 10, 39, "Random count values and their constraints (Section 5.3)"),
    ("tb/scoreboard.svh", 82, 89, "Scoreboard: OUT check on every counter clock falling edge"),
    ("tb/scoreboard.svh", 108, 119, "Scoreboard: read check, only where the datasheet defines the value"),
    ("tb/sva/pit_assertions.sv", 230, 240, "Two of the per-counter assertions"),
    ("tb/pit_cov.svh", 27, 33, "The 108-cell configuration covergroup"),
]


def sources():
    files = []
    for ln in (ROOT / "files.txt").read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            files.append(ln)
    rows = [["File", "Lines", "Purpose"]]
    total = 0
    for f in files:
        n = len((ROOT / f).read_text(encoding="utf-8", errors="replace").rstrip("\n").split("\n"))
        total += n
        rows.append([f"`{f}`", str(n), PURPOSE.get(Path(f).name, "")])
    rows.append(["Total", str(total), ""])
    table(rows, size=9)
    caption("*Table E1. Source files in compile order (`files.txt`).*")
    doc.add_heading("Key excerpts", level=2)
    for path, a, b, title in EXCERPTS:
        lines = (ROOT / path).read_text(encoding="utf-8").split("\n")[a - 1:b]
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        inline(p, f"*{title}* (`{path}`, lines {a} to {b})", size=10, color=GREY)
        code_block("\n".join(lines), size=8)


def regression_log():
    log = (ROOT / "results" / "eda_regression_2026-11-21_closure.log").read_text(
        encoding="utf-8", errors="replace")
    code_block(log, size=6)


# ------------------------------------------------------------------ cover pages
def centered(text, size, color=None, bold=False, italic=False, after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold, r.italic = bold, italic
    if color is not None:
        r.font.color.rgb = color
    return p


for _ in range(3):
    doc.add_paragraph()
centered("San Francisco State University", 18, ACCENT, bold=True)
centered("School of Engineering", 12, GREY, after=30)
centered("ENGR 895 Applied Research Project", 12, after=40)
rule(doc.add_paragraph())
centered(TITLE_1, 18, bold=True, after=4)
centered(TITLE_2, 24, ACCENT, bold=True, after=4)
p = centered("Using a Class-Based, Datasheet-Driven SystemVerilog Testbench", 12, GREY,
             italic=True, after=4)
rule(p)
for _ in range(4):
    doc.add_paragraph()
centered("Final Project Report", 13, GREY, italic=True)
page_break()

for _ in range(2):
    doc.add_paragraph()
centered("Submitted by", 11, GREY)
centered("Dharini Patel  (924972630)", 15, bold=True)
centered("Master of Science in Electrical and Computer Engineering", 11.5, after=40)
centered("Advisors", 11, GREY)
centered("Prof. Hamid Mahmoodi", 12.5, bold=True, after=2)
centered("Prof. Hao Jiang", 12.5, bold=True, after=40)
centered("Fall 2026", 11.5, GREY)
centered("Submitted December 11, 2026", 11.5, GREY)
centered("Simulator: Synopsys VCS X-2025.06-SP1 (EDA Playground)", 10, GREY)
centered("Lint and model cross-check: Verilator 5.020", 10, GREY)
page_break()

# footer page numbers from here on (the cover pages are in the first section)
body_sec = doc.add_section(WD_SECTION.CONTINUOUS)
body_sec.footer.is_linked_to_previous = False   # unlink first, or the text lands on the cover
fp = body_sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Dharini Patel  |  KF8253 Verification  |  Page ")
r.font.size, r.font.color.rgb = Pt(9), GREY
field(fp, "PAGE", size=9, color=GREY)

# ------------------------------------------------------------------ body from Markdown
lines = SRC.read_text(encoding="utf-8").splitlines()
i = 0
first_h1 = True
while i < len(lines):
    ln = lines[i].rstrip()
    s = ln.strip()
    if not s:
        i += 1
        continue
    if s == "[[TOC]]":
        page_break()
        h = doc.add_paragraph()            # looks like Heading 1 but stays out of the TOC
        h.paragraph_format.space_after = Pt(8)
        hr = h.add_run("Table of Contents")
        hr.bold, hr.font.size, hr.font.color.rgb = True, Pt(17), ACCENT
        tp = doc.add_paragraph()
        field(tp, 'TOC \\o "1-2" \\h \\z \\u')
        i += 1
        continue
    if s == "[[REQUIREMENTS]]":
        requirements(); i += 1; continue
    if s == "[[SOURCES]]":
        if PREVIEW:
            doc.add_paragraph("(source listings left out of the preview)")
        else:
            sources()
        i += 1
        continue
    if s == "[[REGRESSION_LOG]]":
        regression_log(); i += 1; continue
    if s.startswith("## Abstract"):
        doc.add_heading("Abstract", level=1)
        i += 1
        continue
    if s.startswith("# "):
        title = s[2:].strip()
        if first_h1 or title.startswith(("Appendix", "References")):
            page_break()
        first_h1 = False
        doc.add_heading(title, level=1)
        i += 1
        continue
    if s.startswith("## "):
        doc.add_heading(s[3:].strip(), level=2)
        i += 1
        continue
    if s.startswith("!["):
        m = re.match(r"!\[(.*)\]\((.*?)(?:\|([\d.]+))?\)", s)
        cap, path, width = m.group(1), m.group(2), float(m.group(3) or BODY_W)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str((SRC.parent / path).resolve()), width=Inches(width))
        caption(cap)
        i += 1
        continue
    if s.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                rows.append(cells)
            i += 1
        table(rows)
        continue
    if s.startswith("*Table"):
        caption(s)
        i += 1
        continue
    if s.startswith("- "):
        p = doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        inline(p, s[2:])
        i += 1
        continue
    if re.match(r"\d+\. ", s):
        # numbers written out, so each list starts at 1 (Word's List Number keeps counting)
        num, rest = re.match(r"(\d+)\.\s+(.*)", s).groups()
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        inline(p, f"{num}.\t{rest}")
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.35))
        i += 1
        continue
    # paragraph: join following non-blank, non-special lines
    buf = [s]
    i += 1
    while i < len(lines) and lines[i].strip() and not re.match(
            r"(#|- |\d+\. |\||!\[|\[\[|\*Table)", lines[i].strip()):
        buf.append(lines[i].strip())
        i += 1
    p = doc.add_paragraph()
    inline(p, " ".join(buf))
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if buf[0].startswith("["):          # reference list entry: hanging indent, left aligned
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.45)
        p.paragraph_format.first_line_indent = Inches(-0.45)
        p.paragraph_format.line_spacing = 1.15
        for r in p.runs:
            r.font.size = Pt(10.5)

doc.save(OUT)
print(f"wrote {OUT}")
print("Next: tools/update_report.ps1 fills the table of contents and writes the PDF via Word.")
