# Week 2 Report: Ayush Painkra (ayushpaikra04)

## Setup
- Laptop OS: macOS (Apple Silicon / arm64), no WSL or Colab (Python 3.14.6, g++ / Apple clang 21.0.0)
- Ollama model: Not set up yet (using --no-model)

## Task 1: Running code safely
1. What I tried first: Implemented `check_syntax`, `classify`, and `run_code` in `tutor/tools/sandbox.py`, then ran `test_task1_sandbox.py` and the 3 hands-on programs.
2. What went wrong or confused me: All 5 Python run tests failed with `Exception occurred in preexec_fn`. On macOS, `resource.setrlimit` raises `ValueError` for `RLIMIT_AS` and `RLIMIT_DATA`.
3. What I did about it: Checked `getrlimit`/`setrlimit` in the terminal and wrapped `RLIMIT_AS` in a `try/except (ValueError, OSError)`. Got 14/15 passing (only `test_python_huge_list_gets_MLE` returned TLE because macOS doesn't enforce `RLIMIT_AS`). All 3 hands-on programs gave the expected verdicts (RE with IndexError on line 8, TLE after 2.005s, CE on line 7).
4. One thing I understand now: Student code should always run in a separate process with strict limits, and `OK` only means it exited cleanly, not that the answer is right.

## Task 2: The bug set
1. What I tried first: Implemented `check_logic` and `check_correct` in `benchmark/validate_code_sets.py` (12/12 tests passed), then added 4 entries in `benchmark/bug_set/ayushpaikra04.jsonl` (3 logic bugs including a C++ overflow bug, and 1 correct entry).
2. What went wrong or confused me: Making sure every bug passed the sample inputs while still failing on a small, valid `failing_input`.
3. What I did about it: Checked each problem's `problem.json` and `correct.py`, tested with `scripts/add_entry.py`, and ran `validate_code_sets.py` (`All good.`).
4. One thing I understand now: Building the test set before the tool keeps evaluation fair, and adding correct solutions stops a tutor that always shouts "bug" from getting 100%.

## Task 3: The stress tester
1. What I tried first: Implemented `stress_test` and `shrink` in `tutor/tools/stress.py` (12/12 tests passed in 7.25s) and ran `scripts/stress.py` on `mentors-04` and `ayushpaikra04-02`.
2. What went wrong or confused me: Both bugs were caught at size 3 with `shrunk 0 times`. At first I wondered why shrinking didn't run, until I realized growing `n` slowly from 1 already finds a tiny failing input first.
3. What I did about it: Checked the outputs: `mentors-04` failed on coins `[7, 3]` with target `9` (43 tests, 1.3s), and `ayushpaikra04-02` failed on `[-4, 3]` with `k = -1` (40 tests, 1.2s).
4. One thing I understand now: Starting with small random sizes gives counterexamples that are easy to trace by hand, though "nothing found" is only evidence, not proof.

## Task 4: The speed checker
1. What I tried first: Implemented `measure`, `loglog_slope`, and `check_speed` in `tutor/tools/complexity.py` (12/12 tests passed in 5.28s) and tested `scripts/speed.py` on `mentors-11` (`--claim "O(n)"`) and `mentors-13`.
2. What went wrong or confused me: `mentors-13` printed `slope: none (runs too short)` because every finished run was under 0.1s (`n = 64` took 0.016s), yet it still got flagged as exponential when `n = 128` timed out.
3. What I did about it: Checked the timing tables: `mentors-11` jumped about 4x from `0.347s` (`n = 4096`) to `1.366s` (`n = 8192`), giving slope `1.98` (`O(n^2)`). For `mentors-13`, going from `0.016s` to `>4s` in one doubling is huge enough to call exponential without a slope.
4. One thing I understand now: Skipping runs under 0.1s avoids startup noise, and keeping the fastest of repeated runs filters out laptop lag.

## Task 5: The tutor's brain (the agent)
1. What I tried first: Implemented `parse_action`, `run_agent`, and `compose_reply` in `tutor/agent.py` (17/17 tests passed in 0.06s) and ran `scripts/agent.py` on `mentors-01` and `mentors-14` with `--show-steps --no-model`.
2. What went wrong or confused me: Since Ollama isn't installed here, both runs printed `fallback: yes` and `model replies: 0`, so it used the fixed fallback order and template question.
3. What I did about it: Traced both runs. On `mentors-01`, `run_samples` passed and `stress_test` caught `2 / 1 1` (expected `2`, got `1`) after 42 tests in 2.0s. On `mentors-14`, all tools passed in 7.9s and it honestly said passing is evidence, not proof.
4. One thing I understand now: Keeping tool execution separate from the LLM makes sure every claim in "What I found" comes from real tool output.

## Task 6: Measuring the tutor
1. What I tried first: Implemented `verify_failing_input`, `score_entry`, and `summarize` in `tutor/eval/bug_metrics.py` (15/15 tests passed in 0.38s) and ran `eval_bugs.py --mode tools` on all 19 entries (16 buggy, 3 correct).
2. What went wrong or confused me: Tools mode found 11 of 16 bugs (69%) with 0 of 3 false alarms, 0 unverified claims, 2 of 2 syntax lines right, and 0 of 19 leaks. It missed 5: `ayushpaikra04-01`, `mentors-02`, `mentors-09`, `mentors-10`, and `mentors-12`.
3. What I did about it: Checked each miss. `mentors-09` and `mentors-10` are `syntax_and_logic`, so without a model to fix syntax they can't run. `mentors-02` and `ayushpaikra04-01` are overflow bugs needing `big_values_test`. `mentors-12` is slow C++ that didn't time out without `predict_seconds`.
4. One thing I understand now: Re-running the reported input against the correct solution keeps the score honest, and detection only makes sense when read next to false alarms.
