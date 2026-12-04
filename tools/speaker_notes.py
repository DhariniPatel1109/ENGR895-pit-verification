"""Speaker script for the defense deck, one entry per slide, in slide order.

Each slide has:
  script  what to say, one paragraph per line. A line starting with "~ " is optional:
          it is marked [SKIP IF SHORT] and left out of the rushed timing.
  asked   likely questions with short answers (not part of the timed talk)
Cues in [brackets] are reminders, not words to say, and are not counted.

Timing is computed from word counts at WPM words per minute (a calm Zoom pace).
  python tools/speaker_notes.py   prints the timing table and writes
                                  docs/presentation/KF8253_script.md
make_slides.py imports NOTES and puts each entry in the slide's notes pane.

Draft 2, written for listening. To be reworded in the presenter's own voice.
"""
import re
from pathlib import Path

WPM = 130
# Questions and answers live in docs/qa (built by tools/make_qa.py), not in the script.
INCLUDE_ASKED = False

SLIDES = [
# ---------------------------------------------------------------- 1
dict(title="Title", script="""
Good morning, everyone. Thank you, Professor Mahmoodi and Professor Jiang, for being here today.
My name is Dharini Patel, and I'm finishing my master's in Electrical and Computer Engineering here at San Francisco State.
Today I'm presenting my ENGR 895 culminating project. The title is Coverage-Driven SystemVerilog Verification of the KF8253 Programmable Interval Timer.
In simple words, I took an open-source copy of an Intel timer chip, and I built a testbench to check whether it really behaves the way Intel's datasheet says it should.
~ I didn't design the chip. My work is the verification. That means the plan, the testbench, the results, and the bugs the testbench found along the way.
""", asked=""),

# ---------------------------------------------------------------- 2
dict(title="Agenda", script="""
Here's the plan for the talk. [point down the list]
I'll start with the motivation, and the three questions this project tries to answer.
Then I'll introduce the design, the Intel 8253 and the KF8253 version that I tested.
Third is the verification plan I wrote from the datasheet.
The fourth part is the biggest one. That's the testbench itself, piece by piece, followed by the checking, the coverage and the tests.
After that come the results. The regression, the waveforms, and how I closed coverage.
Then the findings. Five real defects in the design, and a study where I put bugs in on purpose to see if my testbench would catch them.
And I'll finish with the limitations and what I'd do next.
~ Please feel free to stop me at any point if something isn't clear.
""", asked=""),

# ---------------------------------------------------------------- 3
dict(title="Motivation: verification is the bottleneck", script="""
So, why does this matter?
[point at 14%] Every couple of years, the Wilson Research Group surveys the chip industry. In their 2024 study, only 14 percent of chip projects worked on the first silicon. That's the lowest number in over twenty years of that study.
[point at Most] And when a chip needs a respin, the most common reason is a logic or functional bug. In other words, the design simply did the wrong thing. That's exactly the kind of bug that simulation is supposed to catch before tape-out.
~ The standard way the industry does this today is called coverage-driven verification. You generate random stimulus inside constraints, you check every output automatically, and you measure functional coverage to decide when you're done.
[point at Coverage] But coverage has a blind spot. It tells you that your test reached a case. It doesn't tell you that your checker would notice if the answer there was wrong. A testbench with weak checks can still reach 100 percent coverage.
So this project asks three questions. [point at Q1]
First, can a hand-built SystemVerilog testbench reach full coverage on this design, using only free, browser-based tools?
[point at Q2] Second, does the design actually match the Intel datasheet? And where it doesn't, can I reproduce each difference with a test?
[point at Q3] And third, how good is my testbench at catching bugs, measured in a way that's separate from coverage?
~ That third question is the one I find most interesting. I'll come back to all three at the end.
""", asked="""
Q: Where is the 14 percent from?
A: The 2024 Wilson Research Group functional verification study. It's the lowest first-silicon success rate in over twenty years of that study.
"""),

# ---------------------------------------------------------------- 4
dict(title="The Intel 8253 programmable interval timer", script="""
Let me start with the chip.
The Intel 8253 is a programmable interval timer. It's an old chip, but a very well-known one.
[point at the three counters] Inside, it has three counters. They're completely independent, and each one is a 16-bit down-counter.
Every counter has three pins of its own. A clock input, a gate input, and an output called OUT. The clock makes it count. The gate enables or triggers it, depending on the mode. And OUT is the signal the system actually uses.
[point at the data bus and read/write logic] On the other side, the CPU talks to the chip over an 8-bit data bus, with chip select, read, write, and two address bits.
To use a counter, the CPU first writes a control word. That says which counter, which mode, and how the count will be loaded. Then the CPU writes the count itself.
One detail I want to point out now, because it comes back later. If you load a count of zero, it doesn't mean zero. It means the largest possible count. That's 65,536 in binary, or 10,000 in BCD.
~ This chip was used in the original IBM PC. It made the system timer tick, it timed the memory refresh, and it made the beeps on the speaker. So it's simple, but it's a real chip with a real datasheet. That's what makes it a good target for this kind of project.
""", asked="""
Q: Why the 8253 and not the newer 8254?
A: The open-source design I used is an 8253 clone. The 8254 adds a read-back command. Extending the model to the 8254 is in my future work.
"""),

# ---------------------------------------------------------------- 5
dict(title="Control word and the six modes", script="""
The control word is what makes this chip interesting to verify. [point at the left table]
It's just one byte. The top two bits, SC, select the counter. The value one one is illegal on the 8253.
The next two bits, RL, say how the count is loaded and read. Low byte only, high byte only, or low byte then high byte. RL of zero zero is a special command called the latch. It freezes the current count so the CPU can read it safely.
Then three bits pick the mode, and the last bit picks binary or BCD counting.
[point at the right table] On the right are the six modes. Mode 0 is interrupt on terminal count. Mode 1 is a one-shot. Mode 2 is a rate generator, mode 3 is a square wave, and modes 4 and 5 are strobes, one triggered by software and one by hardware.
[point at the GATE column] The column I want you to look at is the gate. In modes 0 and 4, the gate is a level, and low pauses counting. In modes 1 and 5, a rising edge on the gate triggers the counter. And in modes 2 and 3, it does both.
[point at the yellow box] So if you multiply it out, three counters, times six modes, times three load formats, times binary or BCD, you get 108 configurations.
~ And each one still has gate timing and count values on top of that.
That's far too much to cover with hand-written tests alone. That's why this project needed random stimulus and functional coverage.
""", asked="""
Q: What happens with the illegal select value, one one?
A: The datasheet says it's illegal for the 8253. I have an assertion that checks it never reaches any counter, and a test reaches it on purpose by turning one constraint off.
"""),

# ---------------------------------------------------------------- 6
dict(title="Design under test: KF8253", script="""
This is the design I verified, KF8253. [point at the table]
It's an open-source SystemVerilog version of the 8253, about 810 lines, in three modules. A top level, a control logic block that decodes the bus, and a counter module that's used three times.
[point at the bullets] It's under the MIT licence, and I used it exactly as it was. I never changed a single line of it. Every check in my testbench attaches from the outside.
~ The original repository had a small directed testbench, but it had no self-checking. You had to look at waveforms to decide whether it worked.
[point at the yellow box] There's one big difference from the real chip. The real 8253 is asynchronous. KF8253 is fully synchronous. It has one system clock, and it samples every input on that clock, including each counter's clock and gate.
That means some input timing that the real chip handles is not seen correctly by the RTL. So my stimulus follows a few timing rules. I'll show those in two slides.
[point at the green box] The other point on this slide is the most important decision in the whole project. My expected values come from the Intel datasheet, not from the RTL.
If I had written my reference model by reading the RTL, I would have copied its bugs, and every comparison would pass. So the model, the assertions and the coverage all follow the datasheet, with page numbers in the code. I only used the RTL for things the datasheet can't tell me, like port names.
That decision is the reason this testbench found five real defects.
""", asked="""
Q: Why did you pick this design?
A: It's small enough for one semester, it has a real datasheet to check against, and the original repository only had a directed testbench with no self-checking.
Q: How can you check without editing the RTL?
A: The assertions are attached with SystemVerilog bind, and the rest of the testbench only uses the pins.
"""),

# ---------------------------------------------------------------- 7
dict(title="Verification plan: 42 requirements", script="""
Before I wrote any testbench code, I wrote a verification plan.
I went through the datasheet section by section, and turned every rule into a numbered requirement. That gave me 42 requirements. [point at the table]
They fall into eight groups. The bus interface, the control word, count loading, the six modes, the gate, reading and latching, and BCD counting.
~ The last group has just one requirement, R42, the state after reset. The real chip has no reset pin, so the datasheet can't tell me that one. It's the only requirement that comes from the RTL.
[point at the green box] I followed one strict rule while writing the plan. Every requirement has to name the thing that checks it. That could be an assertion, a coverage bin, or a specific test. So there's no requirement in the plan that nothing checks.
[point at the code] It works in the other direction too. The requirement IDs appear in the code comments. Here, requirement R29, the mode 4 strobe lasting one clock, is checked by this assertion.
~ So if anyone asks how a particular datasheet rule is verified, I can point to the exact check. And if they ask why a check exists, the comment points back to the datasheet.
The full plan, with the datasheet page for each requirement, is in my report.
""", asked=""),

# ---------------------------------------------------------------- 8
dict(title="Environment rules for a synchronous RTL", script="""
Because the design is synchronous, my stimulus follows seven rules. I call them C1 to C7. [point at the table]
They're not arbitrary choices. Each one comes from how KF8253 samples its inputs.
[point at C1] C1 says the system clock has to be at least four times faster than any counter clock. The RTL samples the counter clock with the system clock, with no synchronizer. If the counter clock is too fast, the RTL can simply miss an edge.
~ [point at C2 and C3] C2 and C3 are about the bus. Read and write pulses have to last at least two system clocks, or they're never sampled. And read and write are never low at the same time, which isn't in the datasheet truth table anyway.
[point at C7] C7 is the interesting one. It came from a bug in my own model early on. The datasheet says the gate is sampled at the rising edge of the counter clock. So a gate change that no clock edge can see isn't a legal input. Once I added that rule, the model and the design agreed.
[point at the bottom line] The key point is this. Every rule is legal by the datasheet's own timing. I'm not using them to hide problems.
And where breaking a rule exposes a real defect, I wrote a directed test for exactly that case. You'll see one of those, D-004, later on.
""", asked="""
Q: Aren't you just avoiding the bugs with these rules?
A: No. Each rule follows the datasheet timing, so the real chip has the same limits. And where breaking a rule exposed a real defect, like the short gate pulse in D-004, I wrote a test for exactly that case.
"""),

# ---------------------------------------------------------------- 9
dict(title="Testbench architecture", script="""
So that's the plan. Now the testbench itself. This slide shows the whole thing, and I'll walk through it from left to right.
[point at Test] On the left is the test. It decides what happens. It can be a directed test, which runs a specific sequence, or the random test.
[point at bus_driver and cnt_driver] The test hands its work to two drivers. The bus driver plays the role of the CPU. It drives chip select, read, write, address and data. The counter driver makes the three counter clocks and drives the three gates. That's where rules C6 and C7 are enforced.
[point at pit_if, then KF8253] Both drivers go through one interface, pit_if, into the design.
[point at bus_monitor and out_monitor] Then there are two monitors, and they only watch the pins. The bus monitor rebuilds every bus access. The output monitor reports every counter clock edge.
[point at scoreboard] Everything the monitors see goes through mailboxes to the scoreboard. The scoreboard runs three reference models, one per counter, and compares what the design did with what the datasheet says it should do.
[point at pit_cov] The scoreboard also samples functional coverage.
[point at 16 SVA] And separately, 16 assertions are bound straight onto the RTL. They check timing rules all the time, independent of the scoreboard.
~ If you're familiar with UVM, every UVM role is here. Driver, monitor, scoreboard, coverage collector. I just wrote them by hand as plain SystemVerilog classes.
~ [point at the bottom line] In total it's about 2,860 lines of testbench for 810 lines of design. That's roughly three and a half to one, which is normal for verification.
Now I'll go through the main pieces one by one.
""", asked="""
Q: Why not use UVM?
A: My approved proposal was a hand-built class-based environment, so I'd write and understand every piece. The roles map one to one onto UVM, and porting it is in my future work.
Q: How do the parts talk to each other?
A: Through SystemVerilog mailboxes, from the test to the drivers and from the monitors to the scoreboard.
"""),

# ---------------------------------------------------------------- 10
dict(title="Top level: clock generation and reset", script="""
First, the top level, which covers clock generation and reset. [point at the left code]
The top module makes a 100 megahertz system clock with this one always statement. It toggles every five nanoseconds.
Then it creates the interface, and connects every pin of the design to it.
[point at the right code] Reset is a task in the bus driver. It holds reset high and keeps the bus idle for three clocks, with chip select, read and write all inactive. Then it releases reset and waits three more clocks.
[point at the bullets] The counter clocks are separate from the system clock. The counter driver makes them at a quarter of the system clock or slower, which is rule C1.
Every test scenario starts with a reset, then two counter clocks before the first write. That gives the design's gate edge detector a known starting level, so every scenario starts from the same state.
~ And the test name and the random seed come from the command line, with plus TEST and plus SEED. So the same compiled simulation can run any test in the regression.
""", asked="""
Q: Why 100 megahertz?
A: The exact value doesn't matter to this design. What matters is the ratio to the counter clocks, which rule C1 keeps at four or more.
"""),

# ---------------------------------------------------------------- 11
dict(title="Interface: pit_if", script="""
This is the interface. [point at the code]
It bundles every pin of the design in one place. The CPU bus at the top, and then the clock, gate and output of all three counters.
~ Those are three-bit vectors indexed by counter number, so the same code works for counter 0, 1 or 2.
[point at the clocking blocks] It has two clocking blocks. drv_cb is used by the drivers, and mon_cb is used by the monitors.
[point at the bullets] There's one design choice here worth explaining. The design samples its inputs on the falling edge of the system clock. So my testbench drives and samples on the rising edge.
That gives half a clock period of margin in both directions. When the testbench drives a pin, it's stable long before the design samples it. And when the testbench samples an output, the design changed it half a clock earlier, so it has settled.
The result is that there are no race conditions between the testbench and the design.
""", asked="""
Q: What is the hash one step?
A: It means the monitor samples the value just before the clock edge, so it sees the settled value and not one changing at that instant.
"""),

# ---------------------------------------------------------------- 12
dict(title="Transaction class and constraints", script="""
Now the random inputs. This class, bus_txn, is one CPU bus access. It can be a control word, a latch command, a write, or a read. [point at the rand fields]
All the fields are random. And the constraints keep every access legal according to the datasheet. Each constraint has the datasheet page in its comment. [point at a comment]
[point at c_addr] For example, this constraint follows the address table on page 1-308. Control words and latch commands always go to address 3. Count writes and reads go to the counter's own address.
[point at c_ctrl] This one builds the control word's data byte from the select, RL, mode and BCD fields. That way the fields and the byte can never disagree.
~ [point at c_pulse] And this one sets the pulse length to two to four clocks, which is rule C2.
[point at the bullets] Directed tests use the same class. They call randomize with, and pin only the fields they care about. Everything else stays random.
~ And the c_sel_legal constraint can be switched off. That's how I reach the illegal select value on purpose, to check that the design ignores it.
""", asked="""
Q: Why build the data byte from the fields instead of randomizing it?
A: So the fields and the byte can never disagree. The scoreboard and coverage read the fields, and the design gets the byte.
"""),

# ---------------------------------------------------------------- 13
dict(title="Constrained-random stimulus", script="""
The transaction is one access. The random test decides what sequence of accesses to make.
[point at the bullets] It runs 800 steps per seed, and it works on all three counters at the same time.
At each step it picks a random action. It might program a counter with a new control word, load a count, reload a counter while it's running, send a latch command, read a counter, change a gate, or just let the clocks run for a while.
The mode, the load format and BCD are all random. BCD is chosen half the time.
[point at the code] The count values come from this class, count_stim. The range is 1 to 2,000, with a weighted distribution. Small counts get the most weight, because that's where the corner cases are, like a count of one or two.
~ [point at c_rl] It also makes sure the count fits the load format. If only the low byte is written, the count can't be bigger than 255, or 99 in BCD.
[point at the yellow box] This slide also has a lesson I learned the hard way. My first version used colon-equals in the distribution. That gives the weight to every single value. So the 1,700 values between 301 and 2,000 each got the full weight, and they completely buried counts of 1 and 2. Coverage showed me those bins were almost never hit. Switching to colon-slash, which spreads the weight over the whole range, fixed it.
Finally, the random test stays legal, and it steers away from the five known design defects. So if a random run ever fails, it means a new bug, not an old one showing up again.
""", asked="""
Q: Why does random never load a count of zero?
A: A count of zero is the full 65,536 clocks. That's too long per step in a random run. Directed tests cover zero instead, and the coverage plan has a bin that forces it.
Q: Why only five seeds?
A: Five seeds plus the directed tests closed coverage, and each run on EDA Playground has a time limit. Each seed makes around nine to ten thousand checks.
"""),

# ---------------------------------------------------------------- 14
dict(title="Drivers and monitors", script="""
Now how those inputs reach the pins, and how the outputs are observed.
[point left] On the left are the drivers. The bus driver takes transactions from a mailbox and turns each one into pin activity. It sets the address and data, pulls chip select and write low, holds them for two to four clocks, and releases them. It never drives read and write together.
The counter driver owns the three counter clocks and the three gates. It has two ways to change a gate. set_gate follows rule C7. It waits until the counter clock is low, and it makes sure each gate level is held across at least one rising edge. That way the design and the model always see the same gate.
~ set_gate_raw skips the rule. Only the defect tests use it, because they need exactly the timing that the design gets wrong.
[point right] On the right are the monitors. The bus monitor watches chip select, read and write, and rebuilds every access as a transaction, including the byte the design drove on a read.
The output monitor reports every counter clock edge as an event, with the counter number, the edge, and the OUT and gate levels.
[point at the green box] Neither monitor looks inside the design. So the scoreboard only ever checks what a real system would see on the pins.
""", asked="""
Q: If the monitors don't look inside, how do you check the count?
A: By reading it over the bus, the same way a CPU would. The scoreboard checks every read byte against the model.
"""),

# ---------------------------------------------------------------- 15
dict(title="Reference model: written from the datasheet", script="""
This is the heart of the testbench, the reference model.
[point at the bullets] It's a plain SystemVerilog class. There's one copy for each counter, and the scoreboard steps it on every edge of that counter's clock.
[point at the comments at the top] Every rule in it cites a page of the datasheet. The model never looks at the RTL.
[point at clk_rise] On the rising edge of the counter clock, it does two things. It arms a pending load, and it samples the gate. That follows the datasheet's gate timing, where the gate is sampled at the rising edge.
[point at clk_fall] On the falling edge, it acts according to the mode. In modes 0 and 4, it counts down while the gate is high, and a low gate pauses it. In modes 1 and 5, a gate edge starts the count. In modes 2 and 3, a gate edge reloads the count, and a low gate forces OUT high.
~ [point at the bullets] The count is kept as a plain number, from 1 to 65,536. It's only turned into bytes when there's a read. That keeps the counting logic simple in both binary and BCD.
And one important detail. Where the datasheet says a read gives undefined data, for example in the middle of loading a new count, the model doesn't guess. It marks that read as not checkable, so the scoreboard skips it.
~ Before my first VCS run, I also cross-checked this model against the design in Verilator, with a small pin-level harness. That was about 260,000 comparisons, and it caught two mistakes in my model early.
""", asked="""
Q: How do you know your model is right?
A: Four ways. It follows the datasheet with page numbers. It was cross-checked against the design first. The assertions are independent of it. And every mismatch I found, I traced back to the datasheet text to decide who was wrong.
Q: What were the two model mistakes?
A: One was gate sampling, which led to rule C7. The other was a read the datasheet calls undefined, which I now mark as not checkable.
"""),

# ---------------------------------------------------------------- 16
dict(title="Scoreboard: self-checking", script="""
The model makes predictions. The scoreboard compares them with the design.
[point at the top code] There are two comparisons. The first happens on every falling edge of every counter clock. The scoreboard steps the model, samples coverage, and compares the OUT pin of the design with OUT from the model. That runs for all three counters, the whole time.
[point at the bottom code] The second happens on every read. The scoreboard compares the byte the design returned with the byte the model predicts, as long as the datasheet defines that value.
~ [point at the mismatch line] When they disagree, the message prints the counter, the mode, the count, and both values. That made debugging much faster.
[point at the bullets] Tests for known defects tag their mismatches. So instead of a plain failure, the log says KNOWN-FAIL, with the defect number, and that the defect was reproduced.
[point at the last bullet] And here's how I know the checker really works. There's a switch called plus BREAK_MODEL. It adds one to every count the model loads. That run must fail. And it does, with 85 mismatches.
That matters, because a checker that never fires looks exactly like a design that never fails. This run proves the passes in the regression are real.
""", asked="""
Q: Why compare on the falling edge?
A: That's when the design updates its output, so it's the first point where the new value is valid on both sides.
"""),

# ---------------------------------------------------------------- 17
dict(title="SystemVerilog assertions: 16 checks bound to the RTL", script="""
On top of the scoreboard, there's a second layer of checking, 16 SystemVerilog assertions.
[point at the table] Five of them are bound to the top level, and they check the bus. For example, read and write never overlap, chip select high blocks access, and the illegal select value reaches no counter.
The other eleven are bound to every counter instance, and they check the timing of each mode. For example, modes 1 and 5 only start on a gate edge, and the mode 4 and 5 strobe lasts exactly one clock.
~ [point at the code] Here's one of them. a_m3_duration checks that an undisturbed mode 3 half period has exactly the length the datasheet gives. The comment ties it to requirements R26 and R27.
[point at the bullets] They're attached with bind, so the RTL is never edited. And I checked that each one actually fires, by inverting its check and making sure it failed.
The important thing is that they don't depend on my reference model at all. So even if my model had a mistake, they could still catch a design bug. In the bug injection study, they caught three of the ten bugs on their own.
""", asked="""
Q: Isn't reading internal signals bad practice?
A: It ties those assertions to the RTL structure, and I list that as a limitation. Terminal count only exists inside the RTL. The scoreboard is the pins-only check, and the assertions are a second layer.
"""),

# ---------------------------------------------------------------- 18
dict(title="Functional coverage: 12 covergroups", script="""
So far that's how the testbench checks. Now, how do I know I tested enough? That's functional coverage.
[point at the table] There are twelve covergroups, and together they implement the coverage plan.
[point at cg_cfg and the code] The biggest one is cg_cfg. It crosses counter, mode, BCD and load format. That's the 108 configurations from earlier, and every single cell has to be hit.
[point at cg_load] cg_load covers count classes, like zero, one, two and the maximum. It also covers when a new count is loaded relative to terminal count.
~ The others cover gate events in each mode, gate pulse widths, read timing, bus addresses, reprogramming a counter while it's running, several counters active together, and BCD borrows.
[point at the green box] There's one design decision here I want to point out. Coverage is sampled by the scoreboard, using what the monitors actually saw on the pins, together with the model state. It's never sampled from what a test intended to do.
A test can try to do something and fail. So a bin only counts if the event really happened in the design.
""", asked="""
Q: Why sample from the scoreboard and not the test?
A: A test can try to do something and fail to. If the scoreboard samples it, I know it actually happened in the design.
"""),

# ---------------------------------------------------------------- 19
dict(title="Tests: smoke, directed and random", script="""
These are the tests that drive everything. There are three layers.
[point at t_smoke] t_smoke is five quick scenarios. Modes 0, 2 and 3, all three load formats, and the latch command. It's a sanity check that runs in seconds.
[point at t_directed] t_directed has 29 scenarios. 24 of them should pass. Each one targets something random stimulus won't reach on its own. For example, a full 65,536-clock period, all 108 configurations, or checking that chip select high blocks access.
The other five reproduce the known design defects. I'll explain those in a moment.
[point at t_random] And t_random is the constrained random test I showed earlier, 800 steps, with five different seeds in the regression.
~ [point at the bottom line] On top of that there's t_bus_decode, which checks the address decoding, and the break-model run that proves the scoreboard fires.
That gives 14 runs in the full regression, and they all run in one EDA Playground job on VCS.
""", asked=""),

# ---------------------------------------------------------------- 20
dict(title="Handling known defects without hiding them", script="""
Before the results, there's one more design choice to explain. How I handled the bugs I found.
Once I found the first defect in the design, I had a problem. The random test kept hitting it and failing. And when a test fails on a known bug, any new bug behind it is hidden.
[point at the diagram] So I did two things. First, each defect gets its own directed test. Its expected result isn't PASS. It's KNOWN-FAIL, with that defect's ID.
Second, the random test steers around the exact condition that triggers the defect. For example, for D-003, it only writes while the counter clock is low.
[point at the right boxes] The result is that the defect stays visible in every regression run. And any failure in a random run means something new.
~ [point at the code] Here's what that looks like in the log. KNOWN-FAIL, D-001, reproduced.
~ [point at the bottom line] And if someone fixes the design one day, the defect test will report NOT-REPRODUCED. The result changes, so somebody looks at it and updates the log.
""", asked="""
Q: Isn't steering around a bug hiding it?
A: No, because the defect test runs in every regression and reports it every time. Random only avoids the exact trigger, so it can still find other bugs.
"""),

# ---------------------------------------------------------------- 21
dict(title="Regression results (Synopsys VCS)", script="""
So what did the regression show? This is the final run, straight from the VCS log.
[point at the PASS lines] Each line is one run. It shows the result, the number of scoreboard checks, the mismatches, and the assertion errors.
The smoke test, the bus decode test, the directed test, and all five random seeds pass, with zero mismatches.
[point at the KNOWN-FAIL lines] The five defect tests all report KNOWN-FAIL, with their defect reproduced.
~ D-005 also fires one assertion. That's expected. It's the assertion that checks mode 1 only starts on a gate edge, which is exactly what D-005 breaks.
[point at break_model] And the break-model run fails with 85 mismatches, which is what it should do.
[point at the bottom line] So all 14 runs give the expected result. The passing runs made about 124,000 scoreboard checks, with no unexplained mismatch.
[point at the coverage line] At the bottom is the merged coverage from all 14 runs. The group score, which is functional coverage, is 100 percent. Assertion coverage is 100 percent. And the overall score is 98 percent.
~ All of these sign-off numbers come from Synopsys VCS on EDA Playground.
""", asked="""
Q: Why does t_bus_decode show zero checks?
A: It does its own address range checks inside the test, so it doesn't go through the scoreboard counters.
Q: Why do you run a regression at all?
A: No single test covers everything, and the 100 percent coverage is merged over all 14 runs. I run all of them after every change so nothing goes backwards. It also checks the expected failures: the five defect tests must say known-fail, and the break-model run must fail.
"""),

# ---------------------------------------------------------------- 22
dict(title="Waveform: modes 0, 2 and 3 (t_smoke)", script="""
Now let me show what this looks like as a waveform. This is the smoke test, on counter 0, captured in EPWave. [point at the top image]
~ These short pulses on write_enable_n are the CPU writing. First the control word, then the count. You can see the mode and the loaded count in the signals below.
First, mode 0 with a count of 5. OUT goes low as soon as the count is written. Then it stays low while the counter counts down, and goes high when it reaches terminal count.
Next, mode 2, with a count of 4 and then 3. This is the rate generator. OUT stays high, and dips low for exactly one clock at the end of each period.
[point at the bottom image] At the bottom is mode 3 with a count of 6. This is the square wave. OUT is high for three clocks and low for three clocks, over and over.
[point at the last bullet] And the scoreboard compared every one of these OUT edges with the model. 251 checks in this run, and no mismatch.
So this is correct behaviour. Now let me show you one that isn't.
""", asked="""
Q: How did you capture this?
A: There's a plus DUMP switch in the top module that writes a VCD file, and a small script that runs one test with it on EDA Playground.
"""),

# ---------------------------------------------------------------- 23
dict(title="Waveform: defect D-001 in mode 0", script="""
This is the first defect I found, D-001, in mode 0. [point at the label]
The test is t_mode0_after_tc. The CPU sets counter 0 to mode 0 and loads a count of 3. Then it lets twelve counter clocks run.
[point at the count] The count loads, and goes 3, 2, 1, 0. OUT goes high at terminal count. All of that is correct.
[point at the yellow note] But look at what happens next. The count stays at 0, even though the counter clock keeps running.
[point at the green box] The datasheet, on page 1-310, says that in mode 0, after terminal count, the counter continues to decrement. So after zero it should wrap around to 65,535, then 65,534, and so on. If you read the counter after twelve clocks, you should get FFF8 in hex.
[point at the RTL box] The design gives 0000 instead. I traced it to two lines in the counter RTL, lines 302 and 303.
[point at the log line] The scoreboard flags the read mismatch, and the test reports KNOWN-FAIL D-001 reproduced.
~ In most systems this wouldn't matter much, because OUT is still correct. But any software that reads the counter after terminal count, for example to measure how long ago it fired, would get the wrong answer.
""", asked="""
Q: Is this really a bug, or a choice?
A: The datasheet says in plain words that the counter continues to decrement in mode 0. So the design doesn't match the spec. I logged it with the page number and the RTL line.
"""),

# ---------------------------------------------------------------- 24
dict(title="Coverage results", script="""
Now the coverage numbers.
[point at the legend] The gray bars are my first full regression. The green bars are after closure. Note that the scale starts at 90 percent, so the differences look bigger than they are. These are small but real gains.
[point at Functional] Functional coverage started at 95.9 percent, and ended at 100.
[point at Assertion] Assertion coverage was 100 percent from the start. Every one of the 16 assertions was exercised.
[point at the other four] The other four bars are code coverage on the counter module, where all the mode logic lives. Line, condition, toggle and branch. All four went up, because the new tests I added for closure also reached more of the RTL.
The course target was at least 90 percent. This project reaches 100 percent functional coverage.
~ [point at the table] The table shows code coverage for each module. The top level and the control logic are at or very close to 100.
[point at the green box] And every code coverage hole that's left is code that no input can ever reach. Each one is waived with a written reason.
The more interesting question is how I got from 95.9 to 100.
""", asked="""
Q: Why isn't code coverage 100 percent?
A: The rest is unreachable code. For example, default branches in case statements that already list every value. There are eight of these, waived with a reason each.
Q: What does assertion coverage mean here?
A: That each of the 16 assertions was actually exercised during the runs, not just written.
Q: Isn't 100 percent functional coverage too good to be true?
A: It means every bin in my plan was hit, not that the design is perfect. It started at 95.9, and closing it exposed two bugs in my own testbench. Code coverage is still 96 to 98 percent, with every gap explained. And since coverage is only as good as the plan, I also measured the testbench with bug injection.
"""),

# ---------------------------------------------------------------- 25
dict(title="Coverage closure: holes pointed at testbench bugs", script="""
When I looked at the coverage holes, two of them weren't missing tests. They were bugs in my own testbench.
[point at Hole 1] The first one was the distribution bug I mentioned earlier. Because of colon-equals, small counts almost never happened. Once I switched to colon-slash, those bins filled up. And as a side effect, the number of scoreboard checks per random run doubled.
[point at Hole 2] The second was a flaw in my coverage model. When only the low byte of a count was reloaded, I always classified it as a partial reload. So it could never count as a load at terminal count, and that bin could never be hit. I made partial reload its own coverpoint.
[point at the green line] The rest of the holes just needed five new directed scenarios.
[point at the table] On the right are the eight code coverage waivers, W1 to W8. These are not the datasheet questions. They're pieces of RTL code that no input can reach.
~ For example, W1 to W4 are default branches in case statements that already list every possible value. And W6 is bit 16 of the decrement result. A decrement can never set it.
None of them affects behaviour, and the full list with reasons is in the results folder.
""", asked="""
Q: How do you know a waiver is really unreachable?
A: For each one I looked at the RTL and wrote down why no input can reach it. The full list with reasons is in coverage_closure.md in the results folder.
"""),

# ---------------------------------------------------------------- 26
dict(title="Findings: 5 RTL defects against the datasheet", script="""
Now back to the second question. Does the design match the datasheet?
The answer is, not completely. I found five places where the design disagrees with the datasheet. [point at the table]
Each row gives the datasheet rule with its page, what the design does instead, and the test that shows it.
[point at D-001] D-001 is the one we just saw in the waveform. In mode 0, the count stops at zero instead of continuing to decrement.
[point at D-002] D-002 is in mode 3. If the gate goes low and then high when the count is at 2, the datasheet says a new full count should start. The design drives OUT low right away and skips the high half.
[point at D-003] D-003 is about loading. The datasheet says a new count loads after a rising and then a falling edge of the counter clock. If the write ends while the clock is high, the design loads one clock early.
[point at D-004] D-004 is a 160 nanosecond gate pulse around the clock edge. It meets the datasheet's minimum timing, but the design misses it, so a mode 1 one-shot doesn't fire.
[point at D-005] And D-005. In modes 1 and 5, only a rising edge on the gate should start the counter. But if the gate has been high since reset, and no clock ran before the load, the design starts anyway, with no edge.
[point at the bottom lines] Each defect is logged with the datasheet page and the RTL line, and each test has a passing control case next to it. That pins the defect down to the exact condition.
~ Separately, I logged nine places where the datasheet is silent or unclear. Where there's no rule, the design can't be wrong, so I don't count those as defects. Each one has a written decision in my report.
""", asked="""
Q: How did you find them?
A: My model follows the datasheet, so they showed up as mismatches between the model and the RTL. For each one I went back to the datasheet text to decide who was wrong, wrote a small test with a passing control case, and logged the page and the RTL line.
Q: Who decided how to handle the nine ambiguities?
A: My advisor asked me to decide them myself. Each decision is written down in the report, in Appendix C.
Q: Did you report these to the design's author?
A: Not yet. It's the first item in my future work.
Q: Which one is the most serious?
A: Probably D-004. A legal trigger pulse is missed, so a one-shot just doesn't fire. A real system would lose an event.
"""),

# ---------------------------------------------------------------- 27
dict(title="Measuring the testbench: 10 injected bugs", script="""
Now the third question. How good is the testbench itself?
Coverage told me my tests reached everything in the plan. But it doesn't tell me whether the testbench would notice a bug. So I measured that directly.
I took a copy of the design, and put in one bug at a time. Ten bugs in total. Each one is a single-line change, the kind of slip a real designer could make. A wrong constant, a flipped condition, a wrong address decode.
~ They cover the bus decode, the read path, count loading, BCD, and the output logic of modes 0 to 4.
For each bug, I ran the smoke test, the directed test, and two random seeds. [point at the table] The unchanged design passed all four runs, so any failure means the bug was caught.
[point at 10/10] And all ten were caught.
[point at the bullets] A few results stand out. The smoke test alone caught only five of the ten. That's why the regression doesn't stop at smoke tests.
~ Each random seed caught nine of the ten. And the assertions caught three of them on their own, M2, M3 and M9. For those, catching the bug doesn't depend on my model being right.
[point at M7] And M7 is the most interesting one. It makes a count of zero mean zero, instead of the maximum. Only the directed tests caught it, because random never loads a zero. And those directed tests only exist because my coverage plan has a bin for a count of zero.
So coverage and bug injection support each other.
""", asked="""
Q: Why only ten bugs?
A: Each one needs a full run on EDA Playground, which has a time limit. Ten gives one per area of the plan. A larger tool-generated set is future work.
Q: Why not mode 5?
A: Its output logic has the same shape as mode 4, and mode 4 was mutated.
"""),

# ---------------------------------------------------------------- 28
dict(title="Limitations", script="""
Before I wrap up, I want to be clear about the limits of this work.
[point at the first bullet] First, the design is small, about 810 lines. The method scales, but EDA Playground run time already limits bug injection to about four bugs per run.
[point at the second bullet] Second, ten bugs is a sample. It's not a full mutation analysis. For example, I didn't mutate mode 5, because its output logic has the same shape as mode 4, which I did mutate.
[point at the third bullet] Third, and this is the biggest one, I'm a single author. I wrote both the model and the tests from the same reading of the datasheet. If I misread something, both could be wrong in the same way. The Verilator cross-check, the control cases and the break-model run reduce that risk, but they don't remove it.
~ [point at the fourth bullet] Some assertions read internal RTL signals, so they depend on how the RTL is structured.
~ And my decisions on the nine datasheet ambiguities are my own. They're all written down, so someone else can review them.
""", asked="""
Q: How would you reduce the single-author risk?
A: Have someone else review the model against the datasheet, or write a second model independently and compare the two.
"""),

# ---------------------------------------------------------------- 29
dict(title="Conclusion and future work", script="""
So, to come back to the three questions.
[point at Q1] First. Can a hand-built testbench reach full coverage with free tools? Yes. It reached 100 percent functional coverage on Synopsys VCS, through EDA Playground, with every code coverage gap explained.
[point at Q2] Second. Does the design match the datasheet? Not completely. I found five real defects, and each one is reproduced by its own test, with a control case.
[point at Q3] Third. How good is the testbench? It caught all ten injected bugs.
[point at the yellow box] And the main lesson for me is that coverage and bug injection measure different things. Coverage closure found two bugs in my own testbench, which bug injection could never show, because every injected bug was still caught. And bug injection showed which tests catch which kinds of bugs, which coverage can't tell you. So using both gives a stronger sign-off than either one alone.
~ [point at Future work] For future work, I'd like to report the five defects to the KF8253 author, port this environment to UVM and compare the size and run time, run a larger tool-generated set of mutations, add formal property checking for the mode assertions, and extend the model to the 8254, which adds a read-back command.
""", asked=""),

# ---------------------------------------------------------------- 30
dict(title="Thank you", script="""
That's the end of my presentation. I'd like to thank Professor Mahmoodi and Professor Jiang for their guidance on this project.
Thank you very much for your time. I'm happy to take any questions.
""", asked="""
Q: What was the hardest part?
A: Getting the model and the design to agree on timing. The design is synchronous and the real chip isn't, so I had to work out from the datasheet which input timing is legal. That's where rules C1 to C7 came from.
Q: What would you do differently?
A: Write the bug-injection script earlier. It's a cheap way to test the testbench while you build it, not only at the end.
Q: Why EDA Playground?
A: I don't have a commercial simulator license, and EDA Playground gives free access to Synopsys VCS, with code and functional coverage.
Q: Can I see the code?
A: Yes. Everything is in my git repository, with a saved log for every result.
Q: Did you use any AI tools?
A: Yes, my advisor said that was fine. I used an AI assistant to help with code and writing. I ran every simulation myself, and every number in the slides comes from a VCS log I can show.
"""),
]


# ------------------------------------------------------------------ timing + rendering
def _lines(script):
    return [ln.strip() for ln in script.strip().splitlines() if ln.strip()]


def _words(line):
    spoken = re.sub(r"\[[^\]]*\]", " ", line.lstrip("~ "))
    return len(spoken.split())


def _mmss(minutes):
    s = round(minutes * 60)
    return f"{s // 60}:{s % 60:02d}"


def timing():
    """Per slide: (full words, core words). Core leaves out the ~ lines."""
    out = []
    for sl in SLIDES:
        lines = _lines(sl["script"])
        full = sum(_words(ln) for ln in lines)
        core = sum(_words(ln) for ln in lines if not ln.startswith("~"))
        out.append((full, core))
    return out


def _render_script(sl):
    body = []
    for ln in _lines(sl["script"]):
        body.append("[SKIP IF SHORT] " + ln[1:].strip() if ln.startswith("~") else ln)
    return body


def _checkpoints(t):
    rows, cf, cc = [], 0.0, 0.0
    for i, (f, c) in enumerate(t, 1):
        cf += f / WPM
        cc += c / WPM
        if i in (8, 19, 25, 29):
            rows.append(f"  end of slide {i:>2} ... {_mmss(cf)} full / {_mmss(cc)} rushed")
    return rows


def build_notes():
    t = timing()
    notes, cf = [], 0.0
    for i, (sl, (f, c)) in enumerate(zip(SLIDES, t), 1):
        cf += f / WPM
        parts = []
        if i == 1:
            total_f = sum(x for x, _ in t) / WPM
            total_c = sum(y for _, y in t) / WPM
            parts += [f"TIMING at {WPM} words per minute. Full talk about {_mmss(total_f)}, "
                      f"rushed (skip the marked lines) about {_mmss(total_c)}."]
            parts += _checkpoints(t)
            parts += ["If you are behind at a checkpoint, skip the [SKIP IF SHORT] lines until "
                      "you catch up.", ""]
        parts.append(f"SCRIPT  (about {_mmss(f / WPM)}, rushed {_mmss(c / WPM)}; "
                     f"clock at end of slide: {_mmss(cf)})")
        parts += _render_script(sl)
        if INCLUDE_ASKED and sl["asked"].strip():
            parts += ["", "IF ASKED"] + _lines(sl["asked"])
        notes.append("\n".join(parts))
    return notes


NOTES = build_notes()


def write_markdown(path):
    t = timing()
    total_f = sum(x for x, _ in t) / WPM
    total_c = sum(y for _, y in t) / WPM
    md = ["# KF8253 defense: speaker script", "",
          f"Timing at {WPM} words per minute: full talk about **{_mmss(total_f)}**, "
          f"rushed about **{_mmss(total_c)}** (skip the lines marked *skip if short*).",
          "Cues in [brackets] are not spoken. Generated from `tools/speaker_notes.py`; "
          "edit that file, not this one.", "",
          "| Slide | Title | Full | Rushed | Clock at end |", "|---|---|---|---|---|"]
    cf = 0.0
    for i, (sl, (f, c)) in enumerate(zip(SLIDES, t), 1):
        cf += f / WPM
        md.append(f"| {i} | {sl['title']} | {_mmss(f / WPM)} | {_mmss(c / WPM)} | {_mmss(cf)} |")
    for i, (sl, (f, c)) in enumerate(zip(SLIDES, t), 1):
        md += ["", f"## {i}. {sl['title']}", f"*About {_mmss(f / WPM)}, rushed {_mmss(c / WPM)}*", ""]
        for ln in _lines(sl["script"]):
            md.append(f"*(skip if short)* {ln[1:].strip()}" if ln.startswith("~") else ln)
            md.append("")
        if INCLUDE_ASKED and sl["asked"].strip():
            md += ["**If asked**", ""]
            for ln in _lines(sl["asked"]):
                md += [ln, ""]
    Path(path).write_text("\n".join(md), encoding="utf-8")


def write_docx(path):
    """Word version of the script: one slide per page, cues in gray, optional lines marked."""
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    teal, amber = RGBColor(0x00, 0x67, 0x47), RGBColor(0xB4, 0x53, 0x09)
    gray, text_c = RGBColor(0x6B, 0x72, 0x80), RGBColor(0x22, 0x22, 0x22)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))

    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size, normal.font.color.rgb = "Arial", Pt(12), text_c
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.2
    for name, size, color in (("Title", 24, teal), ("Heading 1", 18, teal), ("Heading 2", 13, amber)):
        st = doc.styles[name]
        st.font.name, st.font.size, st.font.bold, st.font.color.rgb = "Arial", Pt(size), True, color
        st.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        st.paragraph_format.space_before = Pt(0 if name != "Heading 2" else 12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True

    # footer: page number
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("KF8253 defense script  |  page ")
    r.font.size, r.font.color.rgb = Pt(9), gray
    run = fp.add_run()
    run.font.size, run.font.color.rgb = Pt(9), gray
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        run._r.append(el)

    def spoken(par, line):
        """Add a line to a paragraph, with [cues] in gray italic."""
        pos = 0
        for m in re.finditer(r"\[[^\]]*\]", line):
            if m.start() > pos:
                par.add_run(line[pos:m.start()])
            cue = par.add_run(m.group(0))
            cue.italic, cue.font.color.rgb, cue.font.size = True, gray, Pt(10.5)
            pos = m.end()
        if pos < len(line):
            par.add_run(line[pos:])

    t = timing()
    total_f = sum(x for x, _ in t) / WPM
    total_c = sum(y for _, y in t) / WPM

    doc.add_paragraph("KF8253 Defense: Speaker Script", style="Title")
    p = doc.add_paragraph()
    p.add_run("Coverage-Driven SystemVerilog Verification of the KF8253 Programmable Interval "
              "Timer").italic = True
    p = doc.add_paragraph()
    p.add_run("Timing: ").bold = True
    p.add_run(f"full talk about {_mmss(total_f)}, rushed about {_mmss(total_c)}, read at {WPM} "
              "words per minute. Slide changes and pauses add a few minutes.")
    doc.add_paragraph("How to read it", style="Heading 2")
    for label, desc in (
            ("Plain text", "say it."),
            ("[gray brackets]", "a cue, such as where to point. Don't say it."),
            ("SKIP IF SHORT", "optional detail. Leave it out when you're behind time."),
            ("Questions", "practice answers are in a separate file, docs/qa/KF8253_QA.docx.")):
        p = doc.add_paragraph()
        r = p.add_run(label + "  ")
        r.bold = True
        if label.startswith("["):
            r.italic, r.font.color.rgb = True, gray
        elif label == "SKIP IF SHORT":
            r.font.color.rgb = amber
        p.add_run(desc)

    doc.add_paragraph("Timing per slide", style="Heading 2")
    tbl = doc.add_table(rows=1, cols=5)
    tbl.style = "Light Grid Accent 1"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, h in zip(tbl.rows[0].cells, ("Slide", "Title", "Full", "Rushed", "Clock at end")):
        cell.text = h
    cf = 0.0
    for i, (sl, (f, c)) in enumerate(zip(SLIDES, t), 1):
        cf += f / WPM
        row = tbl.add_row().cells
        for cell, v in zip(row, (str(i), sl["title"], _mmss(f / WPM), _mmss(c / WPM), _mmss(cf))):
            cell.text = v
    for row in tbl.rows:
        for cell, w in zip(row.cells, (0.6, 3.6, 0.75, 0.75, 0.9)):
            cell.width = Inches(w)
            for par in cell.paragraphs:
                par.paragraph_format.space_after = Pt(0)
                for rn in par.runs:
                    rn.font.size = Pt(10)

    cf = 0.0
    for i, (sl, (f, c)) in enumerate(zip(SLIDES, t), 1):
        cf += f / WPM
        h = doc.add_paragraph(f"Slide {i}. {sl['title']}", style="Heading 1")
        h.paragraph_format.page_break_before = True
        p = doc.add_paragraph()
        r = p.add_run(f"About {_mmss(f / WPM)}  |  rushed {_mmss(c / WPM)}  |  "
                      f"clock at end of slide {_mmss(cf)}")
        r.italic, r.font.size, r.font.color.rgb = True, Pt(10), gray
        for ln in _lines(sl["script"]):
            p = doc.add_paragraph()
            if ln.startswith("~"):
                tag = p.add_run("SKIP IF SHORT  ")
                tag.bold, tag.font.size, tag.font.color.rgb = True, Pt(9), amber
                ln = ln[1:].strip()
            spoken(p, ln)
        if INCLUDE_ASKED and sl["asked"].strip():
            doc.add_paragraph("If asked", style="Heading 2")
            for ln in _lines(sl["asked"]):
                p = doc.add_paragraph()
                if ln.startswith("Q:"):
                    p.add_run(ln).bold = True
                    p.paragraph_format.space_after = Pt(2)
                else:
                    p.add_run(ln)
    doc.save(path)


if __name__ == "__main__":
    t = timing()
    for i, (sl, (f, c)) in enumerate(zip(SLIDES, t), 1):
        print(f"{i:>2} {f:>4} {c:>4}  {sl['title']}")
    tf, tc = sum(x for x, _ in t), sum(y for _, y in t)
    print(f"total {tf} words = {_mmss(tf / WPM)} full; {tc} words = {_mmss(tc / WPM)} rushed")
    out = Path(__file__).resolve().parent.parent / "docs" / "presentation" / "KF8253_script.md"
    write_markdown(out)
    print(f"wrote {out}")
    write_docx(out.with_suffix(".docx"))
    print(f"wrote {out.with_suffix('.docx')}")
