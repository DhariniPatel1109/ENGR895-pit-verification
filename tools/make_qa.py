"""Practice questions and answers for the KF8253 defense.

Writes docs/qa/KF8253_QA.md and docs/qa/KF8253_QA.docx.
Run: python tools/make_qa.py
Answers are short and spoken, to be said in the presenter's own words, not read.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "qa"

QA = [
("The project in general", [
("In one or two sentences, what did you do?",
 "I built a class-based, coverage-driven SystemVerilog testbench for KF8253, an open-source copy of the Intel 8253 timer, and checked it against the Intel datasheet. It reached 100 percent functional coverage, found five real bugs in the RTL, and caught all ten bugs I injected on purpose."),
("Why did you pick this design?",
 "It's small enough for one semester, about 810 lines, it has a real datasheet to check against, and the original repository only had a directed testbench with no self-checking. So nobody had measured how well it follows the datasheet."),
("What was your own contribution? You didn't design the chip.",
 "Right, the RTL is someone else's and I never changed it. My work is the verification: the 42-requirement plan, about 2,860 lines of testbench, the reference model, the assertions, the coverage, the regression, the defect analysis and the bug-injection study."),
("What were your three research questions, and the answers?",
 "One, can a hand-built testbench reach coverage closure with free tools? Yes, 100 percent functional. Two, does the RTL match the datasheet? No, I found five defects. Three, how good is the testbench, measured separately from coverage? It caught 10 out of 10 injected bugs."),
("What was the hardest part?",
 "Working out which input timing is legal. The real chip is asynchronous and KF8253 is synchronous, so I used the datasheet's own timing to decide what's legal. That's where rules C1 to C7 came from, especially C7 for the gate."),
("What would you do differently if you started again?",
 "Write the bug-injection script earlier. It's a cheap way to test the testbench while building it, not only at the end."),
("What did you learn?",
 "That coverage and bug injection find different problems. Coverage found two bugs in my own testbench, and bug injection showed that the smoke test alone misses half the bugs. I wouldn't trust either one alone now."),
]),
("The 8253 and KF8253", [
("What does the 8253 do?",
 "It's a programmable interval timer with three independent 16-bit down-counters. The CPU writes a control word and a count, and each counter makes timing signals on its OUT pin, in one of six modes."),
("What are the six modes?",
 "Mode 0 is interrupt on terminal count, 1 is a one-shot, 2 is a rate generator, 3 is a square wave, and 4 and 5 are strobes, one triggered by software and one by the gate."),
("What does the gate do?",
 "It depends on the mode. In modes 0 and 4 it's a level, and low pauses counting. In modes 1 and 5 a rising edge triggers. In modes 2 and 3 it does both."),
("What does a count of zero mean?",
 "The largest count: 65,536 in binary, or 10,000 in BCD."),
("What's the main difference between KF8253 and the real chip?",
 "The real 8253 is asynchronous. KF8253 samples everything on one system clock, including each counter's clock and gate. So some input timing the real chip accepts isn't seen correctly, and the system clock has to be much faster than the counter clocks."),
("Why 108 configurations?",
 "Three counters, times six modes, times three load formats, times binary or BCD. That's 3 times 6 times 3 times 2."),
("What happens with the illegal select value, one one?",
 "The datasheet says it's illegal on the 8253. An assertion checks it never reaches any counter, and a test reaches it on purpose by turning one constraint off."),
("Why the 8253 and not the 8254?",
 "The open-source design is an 8253 clone. The 8254 adds a read-back command. Extending the model to the 8254 is future work."),
]),
("Verification plan", [
("How did you build the verification plan?",
 "I went through the datasheet section by section and wrote 42 numbered requirements in eight groups. Each one names the assertion, coverage bin or test that checks it, so nothing in the plan is left unchecked."),
("Which requirement doesn't come from the datasheet?",
 "R42, the state after reset. The real chip has no reset pin, so that one comes from the RTL."),
("What are C1 to C7?",
 "Seven rules the stimulus follows because the design is synchronous. For example C1, the system clock is at least four times faster than a counter clock, and C7, the gate only changes while the counter clock is low and is held across a rising edge."),
("Aren't those rules just a way to avoid the bugs?",
 "No. Each rule follows the datasheet's own timing, so the real chip has the same limits. And where breaking a rule shows a real defect, like the short gate pulse in D-004, there's a test for exactly that case."),
("What's out of scope?",
 "Electrical characteristics, since an RTL simulation has no pad delays, and features the 8253 doesn't have, like a prescaler or an interrupt controller. My advisor agreed to that scope."),
]),
("Testbench architecture", [
("Walk me through the testbench.",
 "The test makes stimulus. A bus driver plays the CPU and a counter driver makes the counter clocks and gates. They drive the DUT through one interface. Two monitors watch only the pins and send what they see through mailboxes to the scoreboard, which runs three reference models and compares. The scoreboard also samples coverage, and 16 assertions are bound onto the RTL."),
("Why not UVM?",
 "My approved proposal was a hand-built class-based environment, so I'd write and understand every piece. Every UVM role is there, driver, monitor, scoreboard, coverage. Porting to UVM is future work."),
("How do the components talk to each other?",
 "Through SystemVerilog mailboxes, from the test to the drivers and from the monitors to the scoreboard."),
("Why does the testbench drive on the rising edge?",
 "The DUT samples on the falling edge. Driving and sampling on the rising edge gives half a clock of margin both ways, so there are no race conditions."),
("What does hash one step mean in the clocking block?",
 "The monitor samples the value just before the clock edge, so it sees the settled value and not one that's changing at that moment."),
("Why 100 megahertz?",
 "The exact value doesn't matter to this design. What matters is the ratio to the counter clocks, which C1 keeps at four or more."),
("Why is everything in one package?",
 "EDA Playground compiles only two top files, so all the classes are included into one package."),
]),
("Stimulus and constraints", [
("What's in the transaction class?",
 "One CPU bus access: a control word, a latch, a write or a read. All fields are random, and the constraints keep each access legal, with the datasheet page in each comment."),
("Why build the control byte from the fields instead of randomizing it?",
 "So the fields and the byte can never disagree. The scoreboard and coverage read the fields, and the DUT gets the byte."),
("What does the random test do?",
 "800 steps per seed, on all three counters at once. Each step programs a counter, loads or reloads a count, latches, reads, changes a gate, or lets the clocks run. Mode, format and BCD are all random."),
("What's the difference between colon-equals and colon-slash in dist?",
 "Colon-equals gives the weight to every single value. Colon-slash spreads the weight over the whole range. With colon-equals, the 1,700 values from 301 to 2,000 buried counts of 1 and 2. Coverage showed it, and colon-slash fixed it."),
("Why does random never load a count of zero?",
 "A count of zero is a full 65,536 clocks, which is too long for one random step. Directed tests cover zero instead, and the coverage plan has a bin that forces it."),
("Why only five seeds?",
 "Five seeds plus the directed tests closed coverage, and EDA Playground has a run time limit. Each seed makes around nine to ten thousand checks."),
]),
("Reference model and scoreboard", [
("Why write the model from the datasheet and not the RTL?",
 "A model written from the RTL copies the RTL's bugs, and then every comparison passes. Following the datasheet is the reason the testbench found five real defects."),
("How do you know your model is right?",
 "It follows the datasheet with page numbers. I cross-checked it against the DUT on Verilator first, about 260,000 comparisons. The assertions don't depend on it. And for every mismatch I went back to the datasheet text to decide who was wrong."),
("What were the two mistakes you found in your own model?",
 "Gate sampling, which led to rule C7, and reads the datasheet calls undefined, which the model now marks as not checkable."),
("What does the scoreboard compare?",
 "OUT for all three counters on every counter clock falling edge, and every read byte whenever the datasheet defines its value."),
("Why compare on the falling edge?",
 "That's when the design updates OUT, so it's the first point where the new value is valid on both sides."),
("What is plus BREAK_MODEL?",
 "A switch that adds one to every count the model loads. That run must fail, and it does with 85 mismatches. It proves the checker actually fires, so the passing runs mean something."),
("If the monitors don't look inside, how do you check the count?",
 "By reading it over the bus, the same way a CPU would."),
]),
("Assertions", [
("How many assertions, and what do they check?",
 "Sixteen. Five on the top level check the bus, like RD and WR never overlapping and CS high blocking access. Eleven per counter check mode timing, like the mode 3 half period and the one-clock strobe in modes 4 and 5."),
("Why use bind?",
 "So the RTL is never edited. The assertions attach from outside."),
("Isn't reading internal signals bad practice?",
 "It ties those assertions to the RTL structure, and I list that as a limitation. Terminal count only exists inside the RTL. The scoreboard is the pins-only check, and the assertions are a second layer."),
("How do you know the assertions work?",
 "I flipped each check and made sure it failed. And in the bug-injection study, assertions caught three bugs on their own."),
]),
("Coverage", [
("What's in your coverage model?",
 "Twelve covergroups. The biggest crosses counter, mode, BCD and load format, 108 cells. Others cover count values like zero and the maximum, gate events by mode, gate pulse width, read timing and so on."),
("Why sample coverage in the scoreboard and not the test?",
 "A test can try something and fail. Sampling from what the monitors saw means a bin only counts if it really happened in the design."),
("Isn't 100 percent functional coverage too good to be true?",
 "It means every bin in my plan was hit, not that the design is perfect. It started at 95.9, and closing it exposed two bugs in my own testbench. Code coverage is 96 to 98 percent with every gap explained. And since coverage is only as good as the plan, I also measured the testbench with bug injection."),
("How did you get from 95.9 to 100?",
 "Two holes were bugs in my testbench: the colon-equals distribution and a coverpoint that classified a reload wrongly. The rest needed five new directed scenarios."),
("Why isn't code coverage 100 percent?",
 "The rest is code no input can reach, like default branches of case statements that already list every value. There are eight waivers, W1 to W8, each with a reason."),
("What does assertion coverage mean here?",
 "That each of the 16 assertions was actually exercised during the runs, not just written."),
("Are the waivers the same as the A items?",
 "No. Waivers are unreachable RTL code. The A items are places where the datasheet itself is unclear."),
]),
("Tests and regression", [
("What tests do you have?",
 "Three layers. t_smoke is five quick scenarios. t_directed has 29: 24 that should pass and 5 that reproduce the known defects. t_random is 800 steps with five seeds. Plus a bus decode test and the break-model run, 14 runs in total."),
("Why do you run a regression at all?",
 "No single test covers everything, and the 100 percent coverage is merged over all 14 runs. I run all of them after every change so nothing goes backwards. It also checks the expected failures: the five defect tests must say known-fail, and break-model must fail."),
("What does 14 out of 14 mean? Not all of them pass.",
 "It means every run gave its expected result: 8 passes, 5 known-fails and 1 intended fail."),
("How do you handle the known defects in random testing?",
 "Each defect has its own directed test that expects KNOWN-FAIL, and random steers around the exact trigger. So the defect is reported in every run, and any random failure means something new."),
("Isn't steering around a bug hiding it?",
 "No, because the defect test runs in every regression and reports it every time. Random only avoids the exact trigger, so it can still find other bugs."),
("Why does t_bus_decode show zero checks?",
 "It does its own address range checks inside the test, so it doesn't go through the scoreboard counters."),
("How long does the regression take?",
 "All 14 runs fit in one EDA Playground job on VCS."),
]),
("The five defects", [
("What bugs did you find?",
 "Five. D-001, mode 0 count stops at zero instead of continuing to decrement. D-002, a mode 3 gate edge at count 2 skips the high half. D-003, a count loads one clock early if the write ends with the clock high. D-004, a legal 160 nanosecond gate pulse is missed. D-005, mode 1 fires with no gate edge if the gate was high since reset."),
("How did you find them?",
 "They showed up as mismatches between my datasheet model and the RTL, first on Verilator. For each one I checked the datasheet text, wrote a small test with a passing control case, logged the page and RTL line, and reproduced it on VCS."),
("What's a control case?",
 "The same scenario with one thing changed, which passes. For D-002, the gate drop at count 4 instead of 2 works correctly. It shows the bug depends on exactly that condition."),
("Is D-001 really a bug, or a design choice?",
 "The datasheet says in plain words that in mode 0 the counter continues to decrement after terminal count. So the design doesn't match the spec."),
("Which one is the most serious?",
 "Probably D-004. A legal trigger pulse is missed, so a one-shot doesn't fire. A real system would lose an event."),
("Why do most of them happen?",
 "The design is synchronous and the real chip isn't. Edges the real chip would see, like a short gate pulse or a write ending at the wrong clock phase, get missed or mistimed."),
("Did you report them to the author?",
 "Not yet. It's the first item in my future work."),
("Who decided how to handle the nine ambiguities?",
 "My advisor asked me to decide them myself. Each decision is written in the report, Appendix C."),
]),
("Bug injection", [
("What is bug injection, or mutation testing?",
 "Putting small bugs into a copy of the design on purpose and checking that the testbench fails. If it doesn't, the checks are weak or a test is missing."),
("How did you choose the ten bugs?",
 "One per area of the plan, each a realistic one-line slip: a wrong constant, a wrong expression, a flipped condition, a wrong address decode, an added or removed condition."),
("How do you know a catch is real?",
 "The unchanged design passed all four runs, and the script checks each edit landed on the intended line. So any failure comes from the injected bug."),
("What did you learn from it?",
 "The smoke test alone caught only five of ten. Each random seed caught nine. Assertions caught three on their own. And M7, count zero, was caught only by directed tests that exist because of the coverage bin for zero."),
("Why only ten bugs?",
 "Each one needs full runs on EDA Playground, which has a time limit, about four per run. Ten gives one per area. A larger tool-generated set is future work."),
("Why wasn't mode 5 mutated?",
 "Its output logic has the same shape as mode 4, which was mutated."),
]),
("Tools and flow", [
("What tools did you use?",
 "Synopsys VCS on EDA Playground for all sign-off results, coverage and waveforms. Verilator locally for lint and an early model cross-check. Scripts for the regression, bug injection and waveforms."),
("Why EDA Playground?",
 "I don't have a commercial simulator license, and EDA Playground gives free access to VCS with code and functional coverage."),
("How did you capture the waveforms?",
 "A plus DUMP switch in the top module writes a VCD file, and a small script runs one test with it. Then I viewed it in EPWave."),
("Can I see the code?",
 "Yes. It's submitted with the report and it's in my git repository, with a saved log for every result."),
("Did you use any AI tools?",
 "Yes, my advisor said that was fine. I used an AI assistant to help with code and writing. I ran every simulation myself, and every number comes from a VCS log I can show."),
]),
("Limitations and future work", [
("What are the limitations?",
 "The design is small, and ten bugs is a sample. The biggest one is that I wrote both the model and the tests, so one misreading of the datasheet could affect both. Some assertions also depend on RTL internals."),
("How would you reduce the single-author risk?",
 "Have someone else review the model against the datasheet, or write a second model independently and compare. The Verilator cross-check, control cases and break-model run already reduce it."),
("Would this approach scale to a bigger design?",
 "The method would, but the manual EDA Playground flow wouldn't. On a bigger design I'd use UVM, a local simulator, and a tool like Certitude for mutation."),
("What's your future work?",
 "Report the five defects to the author, port the testbench to UVM, run a larger tool-generated mutation set, add formal checking for the mode assertions, and extend the model to the 8254."),
]),
]


def write_md(path):
    n = sum(len(q) for _, q in QA)
    md = ["# KF8253 defense: questions and answers", "",
          f"{n} practice questions. Say the answers in your own words; don't read them.", ""]
    for i, (sec, qs) in enumerate(QA, 1):
        md += [f"## {i}. {sec}", ""]
        for q, a in qs:
            md += [f"**Q: {q}**", "", a, ""]
    path.write_text("\n".join(md), encoding="utf-8")


def write_docx(path):
    from docx import Document
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor
    teal, gray = RGBColor(0x00, 0x67, 0x47), RGBColor(0x6B, 0x72, 0x80)
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(s, side, Inches(0.9))
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.line_spacing = 1.15
    for name, size in (("Title", 22), ("Heading 1", 15)):
        h = doc.styles[name]
        h.font.name, h.font.size, h.font.bold, h.font.color.rgb = "Arial", Pt(size), True, teal
        h.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        h.paragraph_format.space_before = Pt(14 if name != "Title" else 0)
        h.paragraph_format.space_after = Pt(6)
        h.paragraph_format.keep_with_next = True
    n = sum(len(q) for _, q in QA)
    doc.add_paragraph("KF8253 Defense: Questions and Answers", style="Title")
    p = doc.add_paragraph()
    r = p.add_run(f"{n} practice questions in {len(QA)} topics. Say the answers in your own "
                  "words; don't read them.")
    r.italic, r.font.color.rgb = True, gray
    for i, (sec, qs) in enumerate(QA, 1):
        doc.add_paragraph(f"{i}. {sec}", style="Heading 1")
        for q, a in qs:
            qp = doc.add_paragraph()
            qp.paragraph_format.keep_with_next = True
            qp.paragraph_format.space_before = Pt(6)
            qp.paragraph_format.space_after = Pt(1)
            qr = qp.add_run("Q: " + q)
            qr.bold = True
            ap = doc.add_paragraph()
            ap.paragraph_format.left_indent = Inches(0.25)
            ap.add_run(a)
    doc.save(path)


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_md(OUT_DIR / "KF8253_QA.md")
    write_docx(OUT_DIR / "KF8253_QA.docx")
    print(f"{sum(len(q) for _, q in QA)} questions in {len(QA)} topics -> {OUT_DIR}")
