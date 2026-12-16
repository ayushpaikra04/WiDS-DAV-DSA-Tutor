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


## Task 2: Keyword Search with BM25
- **Worked example (`score(["negative", "weights"])` on the 3-doc corpus):**
  - `idf("negative")` = $\ln(1 + (3 - 1 + 0.5)/(1 + 0.5)) = \ln(2.6667) \approx 0.9808$
  - `idf("weights")` = $\ln(1 + (3 - 2 + 0.5)/(2 + 0.5)) = \ln(1.6) \approx 0.4700$
  - Final document scores: `[0.963, 1.039, 0.0]` (Document 1 wins because it matches both `"negative"` and `"weights"`, while Document 0 only matches `"weights"` and Document 2 matches neither).

- **2 queries where BM25 did well:**
  1. `"fenwick tree prefix sum"` — Returned `data_structures/fenwick.md` chunks for all top 5 positions (`score=16.963` down to `13.301`) because `"fenwick"` is a rare, high-IDF keyword unique to those sections.
  2. `"dijkstra shortest path"` — Ranked `graph/dijkstra.md#3` #1 (`score=16.117`) and `graph/dijkstra.md#2` #3 (`score=15.299`), alongside closely related shortest-path algorithms (`desopo_pape.md`, `bellman_ford.md`).

- **2 queries where BM25 failed (and why):**
  1. `"how do I order tasks so each comes after the ones it depends on"` — Completely missed `topological-sort.md` (returning `knapsack.md#10` and `suffix-array.md#10` instead) because the user described the problem conceptually without using the exact domain term `"topological"`.
  2. `"can I paint a graph with two colours"` — Ranked `graph/tree_painting.md` #1–#3 on the literal keyword `"paint"` while burying the true target (`graph/bipartite-check.md#0`) at #4 due to vocabulary mismatch (`"paint"` / `"two colours"` vs. `"bipartite"`).

- *(Level 3)* **Speed, library comparison & hyperparameters:**
  - **Speed-up:** Vectorizing `score()` with a precomputed NumPy inverted index (`{token: (doc_indices, tf_array)}`) reduced 500 searches on the 1,124-chunk corpus from **200.82 ms** (Python loop) to **73.39 ms** (~**2.74× faster**).
  - **Comparison with `rank_bm25.BM25Okapi`:** Top-5 results matched identically on 4 of 5 test queries (`dijkstra shortest path`, `segment tree lazy propagation`, `dynamic programming knapsack`, `bipartite graph matching`) and differed slightly on `fenwick tree prefix sum`. `BM25Okapi` computes $\ln((N - df + 0.5)/(df + 0.5))$ without the `1 +` offset—which produces negative IDF weights when a term appears in more than half the corpus ($df > N/2$)—whereas our $\ln(1 + \dots)$ formulation keeps all IDF scores strictly positive and better behaved.
  - **Tuning `k1` and `b`:** Will evaluate `k1` $\in \{0.9, 1.2, 1.5, 2.0\}$ and `b` $\in \{0.3, 0.5, 0.75, 1.0\}$ on Recall@5 once the Task 4 evaluation set is built.



## Task 3: Meaning Search with Embeddings
- **Cosine similarity sanity checks (`all-MiniLM-L6-v2`):**
  - `"Dijkstra's algorithm"` vs. `"shortest route when roads have costs"` → `0.5142` (higher similarity despite zero shared content words)
  - `"Dijkstra's algorithm"` vs. `"segment tree"` → `0.3421`
  - `"can I paint a graph with two colours"` vs. `"bipartite graph check"` → `0.3232`

- **BM25 vs. Embeddings (`all-MiniLM-L6-v2`) across 5 queries:**

| Query | BM25 Top Result | Dense Top Result | Winner & Why |
|---|---|---|---|
| `"fenwick tree prefix sum"` | `fenwick.md#2` (Overview) | `fenwick.md#1` (Overview) | **Tie / Slight edge BM25** — both return `fenwick.md` in all top 5 slots; BM25 locks onto the rare exact keyword `"fenwick"`. |
| `"how do I order tasks so each comes after the ones it depends on"` | `knapsack.md#10` (miss) | `schedule-with-completion-duration.md#0` (near-miss) | **Neither found `topological-sort.md`** — BM25 had no `"topological"` keyword to match, while dense matched `"order tasks"` to job scheduling rather than DAG dependencies. |
| `"can I paint a graph with two colours"` | `tree_painting.md#0` (`bipartite-check.md#0` at #4) | `tree_painting.md#0` (`bipartite-check.md#3` at #4) | **Hybrid RRF won** — both single retrievers ranked `tree_painting.md#0` #1 due to `"paint"`, whereas RRF boosted `bipartite-check.md#0` and `#1` to #2 and #3. |
| `"find lowest common ancestor in a tree"` | `lca_binary_lifting.md#0` | `lca.md#0` | **Dense (slight edge)** — both return all 5 LCA articles, and dense ranks the general `lca.md#0` overview #1 ahead of specialized variants. |
| `"suffix automaton string matching"` | `suffix-automaton.md#3` | `suffix-automaton.md#17` (Check for occurrence) | **Dense (slight edge)** — both retrieve `suffix-automaton.md` for all top 5, and dense directly matches `"string matching"` to the `"Check for occurrence"` section. |

- **When does each one win, and why?**
  - **BM25 wins** when queries contain exact technical identifiers, rare algorithm names, or specific notation (e.g., `"fenwick"`, `"lca"`, `"dijkstra"`), because high IDF weights give immediate precision without semantic drift.
  - **Embeddings win** when queries use paraphrases, natural-language task descriptions, or synonyms (e.g., matching `"string matching"` to `"Check for occurrence"`), because dense vectors represent conceptual meaning rather than exact token overlap.
  - **Why RRF combines ranks rather than raw scores:** BM25 scores are unbounded positive numbers (e.g., `0` to `25+`), whereas cosine similarities lie in `[-1, 1]` (typically `0.3` to `0.85`). Adding raw scores would let BM25 dominate; `1 / (60 + rank)` puts both retrievers on a common scale.

- *(Level 3)* **Caching, model comparison & hybrid:**
  - **Cache speed-up:** Saving the normalized `(1124, 384)` matrix to `.npy` via `_cache_path()` cuts startup/build time from **~3.1 seconds** (18 batches on CPU) to **<1 ms** disk load, while automatically invalidating whenever the model name or chunk text changes.
  - **MiniLM vs. `BAAI/bge-small-en-v1.5` and Hybrid Recall@5:** Evaluated quantitatively on the Task 4 benchmark set below.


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
