"""Speaker notes for the defense deck, one entry per slide, in slide order.

make_slides.py writes these into the notes pane of each slide. Each entry has:
  MUST SAY   the one message of the slide; read only this when short on time
  IF TIME    extra detail, read it straight after MUST SAY when there is time
  IF ASKED   likely questions with short answers
  NEXT       the line that walks into the next slide
Cues in [brackets] are reminders, not words to say.

Draft 1, written for listening: short sentences, plain words. To be reworded in the
presenter's own voice.
"""

NOTES = [
# ---------------------------------------------------------------- 1 title
"""
TIMING CHECKPOINTS (full pace / rushed)
  slide 8, end of the plan ......... 11 min / 6 min
  slide 19, end of the testbench ... 29 min / 14 min
  slide 25, end of coverage ........ 40 min / 20 min
  slide 29, conclusion ............. 48 min / 25 min
If you are behind at a checkpoint, read only MUST SAY until you catch up.

MUST SAY  (30 sec)
Good morning, everyone, and thank you for being here.
My name is Dharini Patel. This is my ENGR 895 project.
The title is Coverage-Driven SystemVerilog Verification of the KF8253 Programmable Interval Timer.
In short, I built a testbench that checks a timer chip design against its original Intel datasheet.

IF TIME  (+20 sec)
KF8253 is an open-source copy of the Intel 8253 timer. I didn't design it.
My work is everything around it: the plan, the testbench, the results, and the bugs it found.

NEXT
Here's how the next fifty minutes are organized.
""",

# ---------------------------------------------------------------- 2 agenda
"""
MUST SAY  (30 sec)
The talk has eight parts. [point down the list]
First, why this work matters. Then the design I verified, and the plan I wrote for it.
The biggest part is the testbench itself.
After that I'll show the results, and what the testbench found.
And I'll finish with the lessons and future work.

IF TIME  (+15 sec)
Please feel free to stop me with questions at any point. I'm happy to go back to a slide.

NEXT
So, why does verification matter?
""",

# ---------------------------------------------------------------- 3 motivation
"""
MUST SAY  (1 min)
[point at 14%] In 2024, the Wilson Research Group study found that only 14 percent of chip projects worked on the first silicon.
And most of the respins come from logic or functional bugs. That's exactly what verification is supposed to catch.
The industry answer is coverage-driven verification.
But coverage has a blind spot. It tells you the test reached a case. It doesn't tell you the checker would notice a wrong answer there.
So my project asks three questions. [point at Q1, Q2, Q3]
One. Can a hand-built testbench reach full coverage with free tools?
Two. Does the design actually match the Intel datasheet?
Three. How good is my testbench at catching bugs, measured separately from coverage?

IF TIME  (+30 sec)
That third question is the one I care about most.
A testbench can hit 100 percent coverage and still miss bugs, if its checks are weak.
So I measured my testbench a second way, by putting bugs into the design on purpose and seeing if they got caught.
I'll answer all three questions at the end.

IF ASKED
Q: Where is the 14 percent from?
A: The 2024 Wilson Research Group functional verification study. It's the lowest first-silicon success rate in over twenty years of that study.

NEXT
Let's start with the chip itself.
""",

# ---------------------------------------------------------------- 4 8253
"""
MUST SAY  (1 min)
The Intel 8253 is a programmable interval timer.
[point at the three counters] It has three counters. They're independent, and each one is 16 bits and counts down.
Each counter has a clock input, a gate input, and an output pin.
The CPU talks to it over an 8-bit bus. It writes a control word to set up a counter, and then the count.
One detail that matters later. A count of zero means the largest count, which is 65,536 in binary, or 10,000 in BCD.

IF TIME  (+30 sec)
This chip was in the original IBM PC.
It made the system timer tick, it timed the memory refresh, and it made the beeps on the speaker.
So it's simple, but it's a real chip with a real datasheet, which makes it a good target for this project.

IF ASKED
Q: Why the 8253 and not the newer 8254?
A: The open-source design I used is an 8253 clone. The 8254 adds a read-back command. Extending the model to the 8254 is in my future work.

NEXT
The control word is what makes this chip hard to verify, so let me show it.
""",

# ---------------------------------------------------------------- 5 control word
"""
MUST SAY  (1 min 15 sec)
[point at the left table] The control word is one byte.
The top two bits pick the counter.
The next two bits say how the count is loaded and read. Low byte only, high byte only, or both.
Then three bits for the mode, and the last bit picks binary or BCD.
[point at the right table] There are six modes. Things like a one-shot pulse, a rate generator, and a square wave.
And the gate behaves differently in each mode. In some modes it pauses counting, in others it triggers it.
[point at the yellow box] Put it all together and there are 108 configurations. That's too many to test one by one, which is why I needed random tests and coverage.

IF TIME  (+30 sec)
The 108 comes from 3 counters, times 6 modes, times 3 load formats, times binary or BCD.
And each configuration also has gate timing and count values on top of that.
Later I'll show a coverage cross that makes sure all 108 actually happen in simulation.

IF ASKED
Q: What happens with the illegal select value, 11?
A: The datasheet says it's illegal for the 8253. I have an assertion that checks it never reaches any counter, and the test reaches it on purpose by turning one constraint off.

NEXT
Now the design I actually tested.
""",

# ---------------------------------------------------------------- 6 KF8253
"""
MUST SAY  (1 min)
The design under test is KF8253. It's an open-source SystemVerilog copy of the 8253, about 810 lines in three modules.
I never changed a single line of it. Every check attaches from outside.
[point at the yellow box] There's one important difference from the real chip. The real 8253 is asynchronous. KF8253 runs everything off one system clock.
So my stimulus has to follow a few timing rules. I'll show them in two slides.
[point at the green box] And the most important decision in my project. My expected values come from the Intel datasheet, not from the RTL.

IF TIME  (+30 sec)
Here's why that matters. If I wrote my reference model by reading the RTL, I would copy its bugs. Then every comparison would pass, and I would find nothing.
So the model, the assertions and the coverage all follow the datasheet, with page numbers in the code.
I only used the RTL for things the datasheet can't tell me, like port names.
That's the reason the testbench found five real defects.

IF ASKED
Q: Why did you pick this design?
A: It's small enough for one semester, it has a real datasheet to check against, and the original repository only had a directed testbench with no self-checking.
Q: How can you check without editing the RTL?
A: The assertions are attached with SystemVerilog bind, and the rest of the testbench only uses the pins.

NEXT
Before writing any code, I wrote a plan.
""",

# ---------------------------------------------------------------- 7 plan
"""
MUST SAY  (1 min)
I went through the datasheet section by section and wrote down 42 requirements.
[point at the table] They're in eight groups, from the bus interface to BCD counting.
[point at the green box] The rule I followed: every requirement has to name the check that covers it. An assertion, a coverage bin, or a test.
So there's no requirement in the plan that nothing checks.

IF TIME  (+30 sec)
[point at the code] The requirement IDs also show up in the code comments. Here, R29 is checked by this assertion.
So anyone can trace a check back to the datasheet, and the other way around.
The full plan is in the report, with the datasheet page for each requirement.

IF ASKED
Q: What is R42, "RTL-defined"?
A: It's the state after reset. The real chip has no reset pin, so the datasheet can't say. That one comes from the RTL, and it's the only one that does.

NEXT
Because the design is synchronous, I also needed some rules for the stimulus.
""",

# ---------------------------------------------------------------- 8 environment rules
"""
MUST SAY  (1 min)
These are the seven rules the stimulus follows. I call them C1 to C7.
They come from the fact that KF8253 samples everything on a system clock.
[point at C1] For example, C1. The system clock has to be at least four times faster than a counter clock. Otherwise the design can miss a counter clock edge.
[point at the bottom line] The key point is that every rule is legal by the datasheet's own timing. I'm not hiding problems with them.
And where breaking a rule shows a real defect, that case gets its own test.

IF TIME  (+30 sec)
[point at C7] C7 came from a bug in my own model early on.
The datasheet says the gate is sampled at the rising edge of the counter clock.
So a gate pulse that no clock edge can see isn't a legal input.
Once I added that rule, my model and the design agreed.

IF ASKED
Q: Aren't you just avoiding the bugs with these rules?
A: No. Each rule follows the datasheet timing, so the real chip has the same limits. And where breaking a rule exposed a real defect, like the short gate pulse in D-004, I wrote a test for exactly that case.

CHECKPOINT: about 11 minutes here at full pace.

NEXT
Now, the testbench itself.
""",

# ---------------------------------------------------------------- 9 architecture
"""
MUST SAY  (1 min 30 sec)
This is the whole testbench on one slide. Let me walk through it from left to right.
[point at Test] The test decides what to do, either directed or random.
[point at the drivers] Two drivers apply the inputs. The bus driver runs the CPU bus. The counter driver makes the counter clocks and gates.
[point at pit_if and KF8253] They drive the design through one interface.
[point at the monitors] Two monitors watch the pins. They don't look inside the design.
[point at scoreboard] Everything they see goes to the scoreboard. It runs three reference models, one per counter, and compares.
[point at pit_cov and SVA] The scoreboard also samples coverage, and 16 assertions are bound right onto the RTL.

IF TIME  (+30 sec)
If you know UVM, every UVM role is here. Driver, monitor, scoreboard, coverage. I just wrote them by hand as plain classes.
In size, it's about 2,860 lines of testbench for 810 lines of RTL. That ratio is normal for verification work.

IF ASKED
Q: Why not use UVM?
A: My approved proposal was a hand-built class-based environment, so I'd write and understand every piece. The roles map one to one onto UVM, and porting it is in my future work.
Q: How do the parts talk to each other?
A: Through SystemVerilog mailboxes, from the drivers' inputs and from the monitors to the scoreboard.

NEXT
I'll go through the pieces now, starting at the top level.
""",

# ---------------------------------------------------------------- 10 clock and reset
"""
MUST SAY  (45 sec)
[point at the always line] The top module makes a 100 megahertz system clock. It's this one line.
Then it connects the interface and the design.
[point at the reset task] Reset holds the bus idle and reset high for three clocks, then lets go.
Every test scenario starts with a reset, so each one starts from a known state.

IF TIME  (+30 sec)
The counter clocks are separate. The counter driver makes them, at a quarter of the system clock or slower. That's rule C1.
After reset, I also run two counter clocks before the first write. That gives the design's gate edge detector a known starting level.
And the test and the random seed are picked from the command line, with plus TEST and plus SEED.

IF ASKED
Q: Why 100 megahertz?
A: The exact value doesn't matter to this design. What matters is the ratio to the counter clocks, which rule C1 keeps at four or more.

NEXT
Next, the interface.
""",

# ---------------------------------------------------------------- 11 interface
"""
MUST SAY  (45 sec)
The interface bundles every pin of the design. The CPU bus, and the clock, gate and output of all three counters.
[point at the clocking blocks] It has two clocking blocks. One for the drivers, one for the monitors.
The design samples on the falling edge, so my testbench drives and samples on the rising edge.
That gives half a clock of setup both ways, and no race conditions.

IF TIME  (+20 sec)
The counter signals are vectors indexed by counter number. So the same code works for counter 0, 1 or 2.

IF ASKED
Q: What is the hash one step?
A: It means the monitor samples the value just before the clock edge, so it sees the settled value and not one changing at that instant.

NEXT
Now, how the random inputs are made.
""",

# ---------------------------------------------------------------- 12 transaction
"""
MUST SAY  (1 min)
This class is one CPU bus access. A control word, a latch, a write or a read.
All the fields are random, and the constraints keep each access legal.
[point at a comment] Each constraint comes from the datasheet, and the comment gives the page.
[point at c_addr] For example, a control word always goes to address 3. And its data byte is built from the select, mode and format fields.

IF TIME  (+30 sec)
Directed tests use the same class. They just call randomize with, and pin the fields they care about.
[point at c_sel_legal] And this constraint can be turned off. That's how I reach the illegal select value on purpose, to check the design ignores it.

IF ASKED
Q: Why build the data byte from the fields instead of randomizing it?
A: So the fields and the byte can never disagree. The scoreboard and coverage read the fields, and the design gets the byte.

NEXT
The transaction is one access. The random test decides what to do with them.
""",

# ---------------------------------------------------------------- 13 random stimulus
"""
MUST SAY  (1 min 15 sec)
The random test runs 800 steps per seed, on all three counters at once.
Each step picks a random action. Program a counter, load a count, latch, read, change a gate, or just let the clocks run.
Mode, format and BCD are all random.
[point at the dist line] Count values use a weighted distribution. Small counts get the most weight, because that's where the corner cases are.
[point at the yellow box] And this is a lesson I learned. I first used colon-equals, which weights each value on its own. The 1,700 large values buried counts of 1 and 2. Coverage caught it, and switching to colon-slash fixed it.

IF TIME  (+30 sec)
The random test also stays away from the five known RTL defects.
That way, any random failure means a new bug, not an old one showing up again.
I run five seeds in the regression. Each seed makes around nine to ten thousand checks.

IF ASKED
Q: Why does random never load a count of zero?
A: A count of zero is the full 65,536 clocks. That's too long per step in a random run. Directed tests cover zero instead, and the coverage plan has a bin that forces it.
Q: Why only five seeds?
A: Five seeds plus the directed tests closed coverage, and each run on EDA Playground has a time limit.

NEXT
Now, how these inputs actually reach the pins.
""",

# ---------------------------------------------------------------- 14 drivers and monitors
"""
MUST SAY  (1 min)
[point left] The drivers apply the inputs.
The bus driver takes a transaction and wiggles the bus pins. It holds each strobe two to four clocks, and never drives read and write together.
The counter driver makes the counter clocks and changes the gates, following rule C7.
[point right] The monitors only watch pins.
The bus monitor rebuilds each bus access. The output monitor reports every counter clock edge, with the output and gate levels.
[point at the green box] Because they never look inside the design, the scoreboard only checks what a real system would see.

IF TIME  (+30 sec)
The counter driver has two ways to change a gate.
The normal one follows rule C7, so the design and the model always see the same gate.
The raw one skips the rule. Only the defect tests use it, because they need exactly the timing the design gets wrong.

IF ASKED
Q: If the monitors don't look inside, how do you check the count?
A: By reading it over the bus, the same way a CPU would. The scoreboard checks every read byte against the model.

NEXT
That brings us to the heart of the testbench, the reference model.
""",

# ---------------------------------------------------------------- 15 reference model
"""
MUST SAY  (1 min 15 sec)
The reference model is a plain class. There's one copy per counter, and it steps on every counter clock edge.
Every rule in it cites a datasheet page. [point at the top comments]
[point at clk_rise] On the rising edge it samples the gate, like the datasheet timing says.
[point at clk_fall] On the falling edge it acts by mode. Modes 0 and 4 count while the gate is high. Modes 1 and 5 start on a gate edge. Modes 2 and 3 reload on a gate edge.
[point at the last bullet] And where the datasheet says a read gives undefined data, the model doesn't guess. It marks that read as not checkable.

IF TIME  (+30 sec)
The model keeps the count as a plain number, from 1 to 65,536, and only turns it into bytes when there's a read.
That keeps the counting logic simple, in both binary and BCD.
Before the first VCS run, I cross-checked this model against the design in Verilator. That was about 260,000 comparisons, and it caught two mistakes in my model early.

IF ASKED
Q: How do you know your model is right?
A: Four ways. It follows the datasheet with page numbers. It was cross-checked against the design first. The assertions are independent of it. And every mismatch I found, I traced back to the datasheet text to decide who was wrong.
Q: What were the two model mistakes?
A: One was gate sampling, which led to rule C7. The other was a read the datasheet calls undefined, which I now mark as not checkable.

NEXT
The model makes predictions. The scoreboard compares them.
""",

# ---------------------------------------------------------------- 16 scoreboard
"""
MUST SAY  (1 min)
The scoreboard makes two comparisons.
[point at the top code] First, on every counter clock falling edge, it compares the output pin with the model, for all three counters.
[point at the bottom code] Second, on every read, it compares the byte the design returned with the model, whenever the datasheet defines it.
[point at the last bullet] And here's how I know the checker really works. A switch called plus BREAK_MODEL adds one to every count in the model. That run has to fail. It does, with 85 mismatches.

IF TIME  (+30 sec)
Tests for known defects tag their mismatches. So the log says KNOWN-FAIL with the defect ID, instead of a plain failure.
And each mismatch message prints the counter, mode, count and both values. That made debugging a lot faster.

IF ASKED
Q: Why compare on the falling edge?
A: That's when the design updates its output, so it's the first point where the new value is valid on both sides.

NEXT
The scoreboard is one layer of checking. Assertions are a second, independent one.
""",

# ---------------------------------------------------------------- 17 assertions
"""
MUST SAY  (1 min)
There are 16 assertions, attached with bind, so the design is never touched.
[point at the table] Five check the bus at the top level. Eleven are bound to every counter and check the timing of each mode.
[point at the code] For example, this one checks that a mode 3 half period has exactly the right length.
They don't depend on my model at all. So if my model were wrong, they'd still catch a design bug.
They caught three of the ten injected bugs on their own.

IF TIME  (+30 sec)
Some of them read internal signals, because terminal count only exists inside the design.
But the expected behaviour always comes from the datasheet.
I also checked that each one actually fires, by flipping its check and making sure it failed.

IF ASKED
Q: Isn't reading internal signals bad practice?
A: It ties those assertions to the RTL structure, and I list that as a limitation. The scoreboard is the pins-only check. The assertions are the second layer.

NEXT
So that's how the testbench checks. Next, how I know I tested enough.
""",

# ---------------------------------------------------------------- 18 coverage definition
"""
MUST SAY  (1 min)
Functional coverage is twelve covergroups, and they follow the coverage plan.
[point at cg_cfg] For example, this one crosses counter, mode, BCD and load format. That's the 108 configurations from earlier, and every one has to be hit.
[point at cg_load] Another one covers count values like zero, one, two and the maximum.
[point at the green box] Coverage is sampled by the scoreboard, from what the monitors actually saw. So a bin only counts if it really happened on the pins, not because a test meant to do it.

IF TIME  (+20 sec)
Other covergroups cover gate events by mode, gate pulse widths, read timing, and reprogramming a counter while it's running.

IF ASKED
Q: Why sample from the scoreboard and not the test?
A: A test can try to do something and fail to. If the scoreboard samples it, I know it actually happened in the design.

NEXT
And here are the tests that drive all of this.
""",

# ---------------------------------------------------------------- 19 tests
"""
MUST SAY  (1 min)
There are three layers of tests.
[point at t_smoke] t_smoke is five quick scenarios, a sanity run.
[point at t_directed] t_directed has 29 scenarios. 24 should pass, and each one targets something random won't reach, like a full 65,536 clock period. The other five reproduce the known defects.
[point at t_random] And t_random is the 800 random steps, with five seeds.
With the bus decode test and the break-model run, the full regression is 14 runs.

IF TIME  (+20 sec)
I'll show later that each layer matters. The smoke test alone catches only half of the injected bugs.

IF ASKED
Q: How long does the regression take?
A: All 14 runs fit in one EDA Playground run with VCS.

CHECKPOINT: about 29 minutes here at full pace.

NEXT
Before the results, one more design choice. How I handled the bugs I found.
""",

# ---------------------------------------------------------------- 20 known defects
"""
MUST SAY  (1 min)
Once I found a bug in the design, I had a problem.
Random tests kept hitting it and failing. That hides any new bug behind the old one.
[point at the flow] So each defect gets its own directed test. Its expected result is KNOWN-FAIL with that defect ID.
And the random test steers around that exact condition.
So the defect stays visible in every run, and any random failure means something new.

IF TIME  (+20 sec)
[point at the bottom line] And if someone fixes the design, the defect test reports NOT-REPRODUCED. The result changes, so somebody looks at it.

IF ASKED
Q: Isn't steering around a bug hiding it?
A: No, because the defect test runs in every regression and reports it every time. Random only avoids the exact trigger, so it can still find other bugs.

NEXT
So what did the regression show?
""",

# ---------------------------------------------------------------- 21 regression
"""
MUST SAY  (1 min)
This is the final regression, straight from the VCS log.
[point down the PASS lines] Every run gives the expected result. Fourteen out of fourteen.
The passing runs made about 124,000 checks, with zero mismatches.
[point at the KNOWN-FAIL lines] The five defect tests all report KNOWN-FAIL, with their defect reproduced.
[point at break_model] And the break-model run fails with 85 mismatches, which it should. That proves the passes are real.

IF TIME  (+30 sec)
[point at the coverage line] At the bottom is the merged coverage from all 14 runs. Group coverage, which is functional coverage, is 100 percent, and so is assertion coverage.
D-005 also fires one assertion, and that's expected. It's the assertion that checks modes 1 and 5 only start on a gate edge.
All the sign-off results come from Synopsys VCS on EDA Playground.

IF ASKED
Q: Why does t_bus_decode show zero checks?
A: It does its own address range checks inside the test, so it doesn't go through the scoreboard counters.

NEXT
Now let me show what this looks like as a waveform.
""",

# ---------------------------------------------------------------- 22 waveform 1
"""
MUST SAY  (1 min)
This is the smoke test on counter 0, captured in EPWave.
[point at the top image] First, mode 0 with a count of 5. The output goes low when the count is written, and goes high when the count reaches zero.
Then mode 2. The output dips low for exactly one clock each period.
[point at the bottom image] And mode 3 with a count of 6. That's a square wave, three clocks high and three clocks low.
The scoreboard checked every one of these output edges. 251 checks, no mismatch.

IF TIME  (+20 sec)
[point at write_enable_n] These short pulses are the CPU writing the control word and the count.
And these signals show what the counter loaded, so you can match each write to the mode change.

IF ASKED
Q: How did you capture this?
A: There's a plus DUMP switch in the top module that writes a VCD file, and a small script that runs one test with it on EDA Playground.

NEXT
That's correct behaviour. Here's one that isn't.
""",

# ---------------------------------------------------------------- 23 waveform D-001
"""
MUST SAY  (1 min 15 sec)
This is the first defect, D-001, in mode 0.
The CPU loads a count of 3. The count goes 3, 2, 1, 0, and the output goes high. All correct so far.
[point at the yellow note] But look at the count after that. It stays at 0, while the clock keeps running.
[point at the green box] The datasheet, page 1-310, says the counter continues to decrement. So it should go to 65,535, then 65,534, and so on.
A read after twelve clocks should give FFF8. The design gives 0000.
The scoreboard flags it, and the test reports KNOWN-FAIL D-001.

IF TIME  (+20 sec)
[point at the RTL box] I tracked it to two lines in the counter RTL, lines 302 and 303.
It probably doesn't matter in most uses, but software that reads the count after terminal count would get the wrong value.

IF ASKED
Q: Is this really a bug, or a choice?
A: The datasheet says in plain words that the counter continues to decrement in mode 0. So the design doesn't match the spec. I logged it with the page number and the RTL line.

NEXT
Now the coverage numbers.
""",

# ---------------------------------------------------------------- 24 coverage results
"""
MUST SAY  (1 min)
[point at the legend] The gray bars are my first full regression. The green bars are after closure.
[point at Functional] Functional coverage started at 95.9 percent and ended at 100.
Assertion coverage was 100 percent from the start.
[point at the other four groups] The other four are code coverage on the counter module. Line, condition, toggle and branch. They all went up too.
Note the scale starts at 90 percent, so these are small but real gains.
The course target was 90 percent. This is 100 percent functional.

IF TIME  (+30 sec)
[point at the table] The table shows code coverage for each module. The top module and control logic are at or near 100.
[point at the green box] Every code coverage hole that's left is code no input can ever reach. Each one has a written reason. I'll show those next.

IF ASKED
Q: Why isn't code coverage 100 percent?
A: The rest is unreachable code. For example, default branches in case statements that already list every value. There are eight of these, waived with a reason each.
Q: What does assertion coverage mean here?
A: That each of the 16 assertions was actually exercised during the runs, not just written.

NEXT
The interesting part is how I got from 95.9 to 100.
""",

# ---------------------------------------------------------------- 25 closure
"""
MUST SAY  (1 min)
When I looked at the coverage holes, two of them weren't missing tests. They were bugs in my own testbench.
[point at Hole 1] The first was the distribution bug I mentioned. Small counts almost never happened. Fixing it also doubled the checks per random run.
[point at Hole 2] The second was in my coverage model. One kind of reload was always classified wrong, so its bin could never be hit.
The rest just needed five new directed scenarios.

IF TIME  (+30 sec)
[point at the table] These eight items are the code coverage waivers, W1 to W8.
These aren't datasheet questions. They're pieces of RTL code that no input can reach.
For example, W6 is bit 16 of the decrement result. A decrement can never set it.

IF ASKED
Q: How do you know a waiver is really unreachable?
A: For each one I looked at the RTL and wrote down why no input can reach it. The full list with reasons is in coverage_closure.md in the results folder.

CHECKPOINT: about 40 minutes here at full pace.

NEXT
Now to the second question. Does the design match the datasheet?
""",

# ---------------------------------------------------------------- 26 defects
"""
MUST SAY  (1 min 15 sec)
No, not fully. I found five places where the design disagrees with the datasheet.
[point down the table] Each row has the datasheet rule, what the design does instead, and the test that shows it.
D-001 is the one we saw in the waveform.
D-002 is a mode 3 gate case. D-003 is a count that loads one clock early.
D-004 and D-005 are gate timing cases. A legal short trigger pulse is missed, and a gate that was high since reset is treated like a new edge.
[point at the bottom line] Each defect test also has a control case that passes. That pins the bug to the exact condition.

IF TIME  (+30 sec)
Separately, I logged nine places where the datasheet is silent or unclear. For example, the state after reset, since the real chip has no reset pin.
Where there's no rule, the design can't be wrong. So I don't count those as defects. Each one has a written decision in my report.

IF ASKED
Q: Did you report these to the design's author?
A: Not yet. It's the first item in my future work.
Q: Which one is the most serious?
A: Probably D-004. A legal trigger pulse is missed, so a one-shot just doesn't fire. A real system would lose an event.

NEXT
Now the third question. How good is the testbench itself?
""",

# ---------------------------------------------------------------- 27 bug injection
"""
MUST SAY  (1 min 15 sec)
Coverage says my tests reached everything. But would the testbench notice a bug?
To find out, I put ten bugs into a copy of the design, one at a time. Each one is a single line change, a realistic slip. A wrong constant, a flipped condition, a wrong address.
[point at 10/10] All ten were caught. And the unchanged design passed every run, so these are real catches.
[point at the bullets] Two results stand out. The smoke test alone caught only five. And M7, the count-of-zero bug, was caught only by directed tests. Those tests exist because my coverage plan has a bin for count zero.

IF TIME  (+30 sec)
Each random seed caught nine of the ten.
The assertions caught three on their own. So for those three, catching the bug doesn't depend on my model being right.
The script also checks that each edit landed on the right line, so a wrong line number can't quietly test the original design.

IF ASKED
Q: Why only ten bugs?
A: Each one needs a full run on EDA Playground, which has a time limit. Ten gives one per area of the plan. A larger tool-generated set is future work.
Q: Why not mode 5?
A: Its output logic has the same shape as mode 4, and mode 4 was mutated.

NEXT
Before I wrap up, the limits of this work.
""",

# ---------------------------------------------------------------- 28 limitations
"""
MUST SAY  (45 sec)
I want to be clear about the limits.
The design is small, and ten bugs is a sample, not a full mutation analysis.
[point at Single author] The biggest risk is that I wrote both the model and the tests. If I misread the datasheet, both could be wrong in the same way.
The Verilator cross-check, the control cases and the break-model run lower that risk, but they don't remove it.

IF TIME  (+20 sec)
Also, some assertions read internal signals, so they depend on how the RTL is built.
And my decisions on the nine datasheet gaps are my own. They're all written down so someone else can review them.

IF ASKED
Q: How would you reduce the single-author risk?
A: Have someone else review the model against the datasheet, or write a second model independently and compare.

NEXT
So, to answer the three questions.
""",

# ---------------------------------------------------------------- 29 conclusion
"""
MUST SAY  (1 min)
[point at Q1] One. Yes, a hand-built testbench on free tools reached 100 percent functional coverage.
[point at Q2] Two. The design doesn't fully match the datasheet. I found five real defects, and each one is reproduced by its own test.
[point at Q3] Three. The testbench caught all ten injected bugs.
[point at the yellow box] And the main lesson. Coverage and bug injection found different weaknesses, so it's worth using both.

IF TIME  (+30 sec)
Coverage closure found two bugs in my own testbench. Bug injection could never show those, because every injected bug was still caught.
And bug injection showed which tests catch which bugs. Coverage can't tell you that.
[point at Future work] For future work, I'd report the defects to the author, port the testbench to UVM, run a bigger tool-generated mutation set, and add formal checking.

CHECKPOINT: about 48 minutes here at full pace.

NEXT
Thank you.
""",

# ---------------------------------------------------------------- 30 thank you
"""
MUST SAY
Thank you for your time. I'm happy to take any questions.

IF ASKED, GENERAL
Q: What was the hardest part?
A: Getting the model and the design to agree on timing. The design is synchronous and the real chip isn't, so I had to work out from the datasheet which input timing is legal. That's where rules C1 to C7 came from.
Q: What would you do differently?
A: Write the bug-injection script earlier. It's a cheap way to test the testbench while you build it, not only at the end.
Q: Why EDA Playground?
A: I don't have a commercial simulator license, and EDA Playground gives free access to Synopsys VCS, with code and functional coverage.
Q: Can I see the code?
A: Yes, everything is in my git repository, with a saved log for every result.
""",
]
