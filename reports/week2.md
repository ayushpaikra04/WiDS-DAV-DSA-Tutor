# Week 2 Report: Ayush Painkra (ayushpaikra04)

Copy this file to `reports/week2.md` and fill it in as you finish each task.
Write it yourself, in your own words. Do not paste AI-written text.
It is about your experience, not about being right. Failed attempts are welcome, and so is "I asked AI to explain X".
A few honest lines per question is enough.

## Setup
- Laptop OS (and WSL or Colab?): macOS (Apple Silicon / arm64), no WSL or Colab (Python 3.14.6, g++ / Apple clang 21.0.0)
- Ollama model I used: Not set up yet (using --no-model)

## Task 1: Running code safely
1. What I tried first: I implemented check_syntax, classify, and run_code in tutor/tools/sandbox.py and ran pytest tests/week2/test_task1_sandbox.py -v along with the three hands-on programs.
2. What went wrong or confused me: All 5 Python run tests failed with subprocess.SubprocessError: Exception occurred in preexec_fn. Checking resource.setrlimit directly in Python showed macOS raises ValueError: current limit exceeds maximum limit for both RLIMIT_AS and RLIMIT_DATA.
3. What I did about it (docs, a friend, AI): I debugged the error with AI, checked getrlimit and setrlimit in the terminal, and wrapped RLIMIT_AS in a try/except (ValueError, OSError). That got 14/15 tests passing (only test_python_huge_list_gets_MLE returned TLE on macOS because RLIMIT_AS isn't enforced here), and all 3 hands-on programs gave the expected verdicts (RE with IndexError on line 8, TLE after 2.005 s, and CE on line 7: expected ':').
4. One thing I understand now: Student code should always run in a separate process with strict limits and sanitizers instead of inside the tutor itself, and a verdict of OK only means the program exited cleanly—not that its answer is correct.


## Task 2: The bug set
1. What I tried first: I implemented check_logic and check_correct in benchmark/validate_code_sets.py, ran pytest tests/week2/test_task2_bug_set.py -v (12/12 passed), and then created 4 entries in benchmark/bug_set/ayushpaikra04.jsonl (3 logic bugs with different bug types including a C++ overflow bug, plus 1 correct entry).
2. What went wrong or confused me: Making sure each logic bug passed the sample inputs while still failing on a small, valid failing_input that matched the problem's exact input rules.
3. What I did about it (docs, a friend, AI): I checked each problem's problem.json and correct.py, tested the entries with scripts/add_entry.py, and verified the full file and mix rules with python benchmark/validate_code_sets.py bug_set/ayushpaikra04.jsonl (All good.).
4. One thing I understand now: Building and verifying the test set before the tool exists keeps evaluation fair, and including correct solutions stops a tutor that always says "bug" from scoring 100%.


## Task 3: The stress tester
1. What I tried first: I implemented stress_test and shrink in tutor/tools/stress.py, ran pytest tests/week2/test_task3_stress.py -v (all 12 passed in 7.25s), and tested scripts/stress.py on mentors-04 and ayushpaikra04-02.
2. What went wrong or confused me: Both bugs were already caught at size 3 before shrinking even needed to do anything (shrunk 0 times), which made me wonder why shrinking didn't run—it's because growing n slowly from 1 to max_n already finds a tiny failing input first.
3. What I did about it (docs, a friend, AI): Checked the outputs against what I expected: mentors-04 failed on coins [7, 3] with target 9 (43 tests, 1.3s), and ayushpaikra04-02 failed on [-4, 3] with k = -1 (40 tests, 1.2s), matching the same bug as my hand-crafted 3, -3 with k = 0 case from Task 2.
4. One thing I understand now: Stress testing finds real counterexamples automatically without guessing them, and starting with small sizes produces inputs that are immediately easy for a student to trace—though "nothing found" is only evidence, not proof, and bugs like overflow still need big values.


## Task 4: The speed checker
1. What I tried first: I implemented measure, loglog_slope, and check_speed in tutor/tools/complexity.py, ran pytest tests/week2/test_task4_speed.py -v (all 12 passed in 5.28s), and tested scripts/speed.py on mentors-11 (with --claim "O(n)") and mentors-13.
2. What went wrong or confused me: For mentors-13, the slope printed "none (runs too short)" because every finished run was under 0.1s (n = 64 took only 0.016s), yet the tool still knew it was exponential when n = 128 timed out past 4s.
3. What I did about it (docs, a friend, AI): Looked closely at the output tables: mentors-11 quadrupled from 0.347s (n = 4096) to 1.366s (n = 8192) for a slope of 1.98 (O(n^2)), and timed out at n = 16384. For mentors-13, the jump from 0.016s at n = 64 to >4s at n = 128 is far bigger than any small power of n allows, which is how the tool identifies exponential growth without a slope.
4. One thing I understand now: Timing a program at doubling sizes lets us see growth directly—skipping runs under 0.1s avoids start-up noise, and repeating runs while keeping the fastest filters out laptop background noise.


## Task 5: The tutor's brain (the agent)
1. What I tried first: I implemented parse_action, run_agent, and compose_reply in tutor/agent.py, ran pytest tests/week2/test_task5_agent.py -v (all 17 passed in 0.06s), and ran scripts/agent.py on mentors-01 and mentors-14 with --show-steps --no-model because Ollama is not installed on my laptop.
2. What went wrong or confused me: Checking how the tutor behaves without a model—both runs printed fallback: yes and model replies: 0, and mentors-01 used the fixed fallback order and template question.
3. What I did about it (docs, a friend, AI): Traced both outputs step by step. On mentors-01, run_samples passed both samples, then stress_test found input 2 / 1 1 (expected 2, printed 1) after 42 tests and stopped in 2.0s. On mentors-14, it ran run_samples, stress_test, and speed_check (7.9s), found nothing wrong, and clearly stated that passing is evidence, not proof.
4. One thing I understand now: Separating tool execution from the LLM guarantees that every fact in "What I found" comes from real tool evidence, and having a fallback plan plus a safe template question keeps the tutor useful and honest even without a local model.


## Task 6: Measuring the tutor
1. What I tried first: I implemented verify_failing_input, score_entry, and summarize in tutor/eval/bug_metrics.py, passed all 15 tests in test_task6_eval.py (0.38s), and ran python scripts/eval_bugs.py --mode tools across all 19 entries (16 buggy, 3 correct).
2. What went wrong or confused me: The tools mode found 11 of 16 bugs (69%) with 0 of 3 false alarms, 0 unverified claims, 2 of 2 syntax lines right, and 0 of 19 leaks, missing 5 entries: ayushpaikra04-01, mentors-02, mentors-09, mentors-10, and mentors-12.
3. What I did about it (docs, a friend, AI): Checked why each of the 5 was missed. mentors-09 and mentors-10 are syntax_and_logic entries, so without a model to repair the syntax they cannot run in tools mode. mentors-02 (and ayushpaikra04-01) need big_values_test to catch overflow. mentors-12 is slow C++ code that doesn't time out within the tested sizes without predict_seconds.
4. One thing I understand now: Counting a bug as "found" only after re-running the reported input against the correct solution keeps the score honest, and reading detection (11 of 16) alongside false alarms (0 of 3) gives a clear picture of what the tutor catches and what it misses.

