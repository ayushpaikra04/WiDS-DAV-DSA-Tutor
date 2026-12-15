# Week 1 Report: Ayush Painkra (ayushpaikra04)

> Copy this file to `reports/week1.md` and fill it in. Short and honest beats long and polished.
> Tables and numbers are great; "I'm not sure why" is a perfectly good answer if you explain what you tried.

## Setup
- LLM provider and model: Google Gemini (gemini 3.8 flash)
- Embedding model: sentence-transformers/all-MiniLM-L6-v2
- Levels completed per task (e.g. T0: 1-2-3, T1: 1-2, ...):

## Task 0: First LLM call
- Best hallucination caught (question / LLM answer / correct answer / why it went wrong): Question: What is the exact time complexity of building a suffix automaton and what are the maximum number of states and transitions?

LLM Answer: Claimed the maximum number of states is 2n - 1 for all n >= 1, and wrote 1 + 1 + 2(n - 1) = 2n - 1 in its step-by-step derivation.

Correct Answer: For n = 1, a suffix automaton has 2 states (the initial empty-string state plus the single character), not 2(1) - 1 = 1. The 2n - 1 upper bound holds only for n >= 2 because the second character also cannot trigger a state clone (1 + 1 + 1 + 2(n - 2) = 2n - 1). 

Why It Got It Wrong: The model recalled the standard 2n - 1 headline bound from competitive programming references and forced its algebraic derivation to end with 2n - 1 without checking the n = 1 base case or simplifying 1 + 1 + 2(n - 1) properly.

- What changing the system prompt did:  Changing the system prompt completely transformed the tone, length, and formatting the tutor prompt produced a concise 4-sentence explanation with a single "RADAR" palindrome example, whereas the pirate prompt generated a multi-section theatrical guide filled with nautical metaphors and section headers. 

- *(Level 3)* average latency, tokens per call, temperature experiment:
Retries & Latency: Implemented exponential backoff (5s, 10s, 20s) and request logging in tutor/llm.py; verified the retry logic in action when hitting Gemini's free-tier rate limit (429) after running baseline and temperature experiments.

Temperature (0.0 vs 1.0): Even at temperature 0.0, outputs showed slight phrasing variation across runs (Pez dispenser, cafeteria trays, cafeteria plates) due to backend sampling non-determinism, though temperature 0.0 kept responses tightly focused and consistent for reproducible evaluation. 

## Task 1: Corpus and chunking
| | fixed-size | heading-based |
|---|---|---|
| chunks | 1858 | 1124 |
| min / median / max size | 108 / 1000 / 1000 | 62 / 1193 / 7061 |

- A badly cut fixed-size chunk and why it would hurt search:
  - **Dijkstra Algorithm (`chunk 0`):** Mixes the article introduction with the start of `## Algorithm`, then cuts off mid-sentence at *"Let's create an array $d[]$ where for each vertex $v"*. Mixing two sections dilutes retrieval relevance, and truncating mid-definition strips out the algorithm's core mechanics.
  - **Sparse Table:** Begins mid-word (*"'s the minimum of the range minimum..."*), splits a Markdown reference URL across chunk boundaries, and ends mid-sentence at *"This time we define "*. Broken tokens hurt keyword matching, and missing context prevents the LLM from knowing what variable is being defined.
- One design decision you made, and why: Used `min_chars=300` and `max_chars=2500` alongside paragraph-boundary splitting (`_blocks()`) so single-line introductions are merged with their neighboring section instead of existing as context-free fragments, while long C++ code blocks remain intact as atomic units rather than getting sliced mid-function.


## Task 2: BM25
- Worked example result (your scores for "negative weights"):
- Queries where BM25 worked / failed, and why:
- *(Level 3)* speed before/after, library comparison, best k1/b:

## Task 3: Embeddings
| query | BM25 good? | embeddings good? |
|---|---|---|
| | | |

- When does each win, in your own words?
- *(Level 3)* cache, model comparison:

## Task 4: Benchmark and evaluation
**All questions:**

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---|---|---|---|
| bm25 | | | | | |
| dense | | | | | |

**My 10 questions:** (same table)

**5 failures analyzed:**
1.
2.
3.
4.
5.

*(Level 3)* experiment tables (chunking, k1/b, models, hybrid), failure categories with counts, and your recommendation:

## Task 5: RAG with citations
- Summary line from `compare_baseline.py`:
- RAG clearly better (question + why):
- Plain LLM better or equal (question + why):
- RAG failed (question + why):
- *(Level 3)* refusal rate on unanswerable questions, citation faithfulness (x/10), prompt experiments:

## Reflection
- The most surprising thing this week:
- What still feels fuzzy:
- 3 questions for my mentor:
  1.
  2.
  3.
