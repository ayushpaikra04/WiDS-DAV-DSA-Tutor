# Week 2 Report: <your name> (<github username>)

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
1. What I tried first:
2. What went wrong or confused me:
3. What I did about it (docs, a friend, AI):
4. One thing I understand now:

## Task 4: The speed checker
1. What I tried first:
2. What went wrong or confused me:
3. What I did about it (docs, a friend, AI):
4. One thing I understand now:

## Task 5: The tutor's brain
1. What I tried first:
2. What went wrong or confused me:
3. What I did about it (docs, a friend, AI):
4. One thing I understand now:

## Task 6: Measuring the tutor
1. What I tried first:
2. What went wrong or confused me:
3. What I did about it (docs, a friend, AI):
4. One thing I understand now:
