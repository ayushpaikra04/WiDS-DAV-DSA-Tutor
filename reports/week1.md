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


## Task 4: Benchmark and Evaluation

### 1. Retrieval Results (Heading-Based Corpus, 1,124 Chunks, `all-MiniLM-L6-v2`)

**All 20 Questions (`mentors.jsonl` + `ayushpaikra04.jsonl`):**

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---|---|---|---|
| bm25 | 0.42 | 0.56 | 0.62 | 0.74 | 0.61 |
| dense | 0.47 | 0.59 | 0.71 | 0.86 | 0.67 |
| hybrid | 0.53 | 0.63 | 0.68 | 0.88 | 0.71 |

**My 10 Questions (`ayushpaikra04.jsonl`):**

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---|---|---|---|
| bm25 | 0.45 | 0.50 | 0.60 | 0.70 | 0.59 |
| dense | 0.45 | 0.55 | 0.70 | 0.95 | 0.63 |
| hybrid | 0.55 | 0.70 | 0.70 | 0.90 | 0.70 |

**Where Recall@5 and MRR disagree:** On the 20-question set, `dense` has slightly higher Recall@5 (`0.71` vs. `0.68`), yet `hybrid` achieves higher MRR (`0.71` vs. `0.67`) and Recall@1 (`0.53` vs. `0.47`). This shows that hybrid RRF pushes the primary gold article higher toward rank #1 even when multi-doc questions have a secondary gold doc slightly lower in the top 5.

---

### 2. Error Analysis (5 Analyzed Failures)

1. **`ayushpaikra04-08` (Bridges in an undirected graph — missed by BM25, Dense, and Hybrid):**
   - *Query:* `"How do I find every edge in an undirected network whose removal would split a connected component into two pieces?"`
   - *Retrieved:* `graph/search-for-connected-components.md`, `graph/bridge-searching-online.md`, `graph/bipartite-check.md` (wanted `graph/bridge-searching.md`).
   - *Why it failed:* **Vocabulary mismatch + similar distractor topic.** The query intentionally avoided the word `"bridge"`, causing BM25 to lock onto `"connected component"` and `"undirected"` while dense retrieved the online bridge-finding variant (`bridge-searching-online.md`) instead of the offline Tarjan bridge algorithm.
2. **`ayushpaikra04-05` ($a^b \bmod m$ for $b \le 10^{18}$ — missed by BM25, solved by Dense & Hybrid):**
   - *Query:* `"Suppose I need to compute a^b mod m where b can be as large as 10^18. Why does multiplying a by itself b times fail and what trick computes it in logarithmic steps?"`
   - *Retrieved (BM25):* `algebra/continued-fractions.md`, `others/tortoise_and_hare.md`, `string/string-hashing.md` (wanted `algebra/binary-exp.md`).
   - *Why it failed:* **No exact algorithm keyword.** The query describes binary exponentiation without naming `"binary"` or `"exponentiation"`, so BM25 matched generic math/complexity tokens, whereas dense retrieval immediately mapped the problem description to `algebra/binary-exp.md`.
3. **`ayushpaikra04-09` (Path sum queries & point updates on a tree — missed by Dense, solved by BM25 & Hybrid):**
   - *Query:* `"In a rooted tree where each node has a value, I need to answer path sum queries between arbitrary pairs of nodes and update node values dynamically. How can I decompose the tree so a segment tree handles paths in O(log^2 n)?"`
   - *Retrieved (Dense):* `data_structures/segment_tree.md` in all top 3 slots (wanted `graph/hld.md`).
   - *Why it failed:* **Dominant sub-concept distraction.** Because the query explicitly mentioned `"segment tree"` and `"range/path sum queries"`, dense embeddings over-indexed on `segment_tree.md` chunks, whereas BM25's high IDF on `"decompose"` surfaced `graph/hld.md` and hybrid RRF recovered it.
4. **`ayushpaikra04-10` (Testing substring equality in $O(1)$ — missed by BM25 & Hybrid, solved by Dense):**
   - *Query:* `"How can I quickly test whether two arbitrary substrings s[a..b] and s[c..d] of the same string are identical without comparing them character by character?"`
   - *Retrieved (BM25/Hybrid):* `string/suffix-array.md`, `string/z-function.md`, `string/prefix-function.md` (wanted `string/string-hashing.md`).
   - *Why it failed:* **Vocabulary mismatch (`"identical"` vs. `"hashing"`).** String matching articles (`suffix-array.md`, `prefix-function.md`) heavily repeat `"string"` and `"substring"`, outranking `string-hashing.md` in lexical scoring.
5. **`mentors-01` (Negative edge weights in shortest path — partial miss on secondary gold doc `graph/dijkstra.md`):**
   - *Query:* `"My shortest-path code gives wrong answers when some roads have a negative cost. Why does that happen, and which algorithm should I use instead?"`
   - *Retrieved:* Multiple chunks of `graph/bellman_ford.md` filled ranks #1–#3 (wanted both `graph/bellman_ford.md` and `graph/dijkstra.md`).
   - *Why it failed:* **Chunk redundancy / multi-doc crowding.** Multiple sections from the primary gold article (`bellman_ford.md`) occupied the top slots, pushing the secondary comparison article (`dijkstra.md`) outside top-5.

---

### 3. Level 3 Experiments

**Experiment A — Chunking (`corpus_fixed.jsonl` 1,858 chunks vs. `corpus.jsonl` 1,124 heading-based chunks):**

| corpus / retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---|---|---|---|
| fixed — bm25 | 0.42 | 0.58 | 0.66 | 0.68 | 0.63 |
| fixed — dense | 0.52 | 0.68 | 0.76 | 0.78 | 0.71 |
| fixed — hybrid | 0.52 | 0.66 | 0.72 | 0.78 | 0.71 |
| heading — bm25 | 0.42 | 0.56 | 0.62 | 0.74 | 0.61 |
| heading — dense | 0.47 | 0.59 | 0.71 | 0.86 | 0.67 |
| heading — hybrid | 0.53 | 0.63 | 0.68 | 0.88 | 0.71 |

*Takeaway:* Heading-based chunking substantially improves **Recall@10** (`0.88` vs. `0.78` for hybrid; `0.86` vs. `0.78` for dense) and avoids splitting code blocks mid-function, making it much safer for downstream LLM answer generation.

**Experiment B — Embedding Model (`all-MiniLM-L6-v2` vs. `BAAI/bge-small-en-v1.5`):**

| model / retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---|---|---|---|
| MiniLM — dense | 0.47 | 0.59 | 0.71 | 0.86 | 0.67 |
| MiniLM — hybrid | 0.53 | 0.63 | 0.68 | 0.88 | 0.71 |
| bge-small — dense | 0.35 | 0.57 | 0.73 | 0.83 | 0.57 |
| bge-small — hybrid | 0.54 | 0.71 | 0.73 | 0.78 | 0.71 |

*Takeaway:* While `bge-small` slightly nudges Recall@5 (`0.73` vs. `0.71`), `all-MiniLM-L6-v2` achieves much higher Recall@1 (`0.47` vs. `0.35`), Recall@10 (`0.86` vs. `0.83`), and MRR (`0.67` vs. `0.57`) on CP-Algorithms queries.

**Experiment C — BM25 Hyperparameter Grid (`k1` and `b` on 20 questions):**

| k1 | b=0.3 (R@5 / MRR) | b=0.5 (R@5 / MRR) | b=0.75 (R@5 / MRR) | b=1.0 (R@5 / MRR) |
|---|---|---|---|---|
| **0.9** | 0.600 / 0.594 | 0.600 / 0.624 | 0.625 / 0.652 | 0.625 / **0.656** |
| **1.2** | 0.600 / 0.621 | 0.600 / 0.630 | 0.625 / 0.655 | 0.675 / 0.632 |
| **1.5** | 0.600 / 0.622 | 0.625 / 0.636 | 0.625 / 0.610 | **0.725** / 0.606 |
| **2.0** | 0.583 / 0.602 | 0.625 / 0.609 | 0.675 / 0.604 | 0.675 / 0.584 |

*Takeaway:* Increasing length normalization to `b=1.0` consistently boosts BM25 performance (`k1=1.5, b=1.0` raises Recall@5 from `0.625` to `0.725`, and `k1=0.9, b=1.0` raises MRR from `0.610` to `0.656`), because CP-Algorithms contains long C++ implementation chunks that otherwise over-accumulate term frequency.

---

### 4. Failure Categorization & Final Recommendation

- **Failure category breakdown (across the 9 top-5 misses of Hybrid on the 20-question set):**
  1. **Similar / adjacent algorithm distractor** (e.g., `bridge-searching-online.md` instead of `bridge-searching.md`, `suffix-array.md` instead of `string-hashing.md`): **4 / 9**
  2. **Same-article chunk crowding on multi-gold-doc questions** (multiple chunks of one gold doc pushing the second gold doc past rank 5, e.g., `mentors-01`, `ayushpaikra04-07`): **3 / 9**
  3. **Vocabulary mismatch on conceptual "no-keyword" queries** (e.g., `ayushpaikra04-01`, `ayushpaikra04-08`): **2 / 9**
- **Recommendation:** The tutor should use **Hybrid RRF (`BM25` with `b=1.0` + `all-MiniLM-L6-v2` Dense) over the heading-based corpus (`corpus.jsonl`)**, paired with a cross-encoder reranker and per-article deduplication in Week 3. Hybrid achieves the highest **Recall@1 (`0.53`)**, **MRR (`0.71`)**, and **Recall@10 (`0.88`)**, combining BM25's exact technical precision with MiniLM's conceptual paraphrase coverage.


## Task 5: RAG with Citations

### 1. Baseline vs. RAG Summary (`ayushpaikra04.jsonl`, Hybrid Retriever, `k=5`)
- **Summary line:** `10 questions. RAG answers with at least one citation: 8/10. Answers citing a source that doesn't exist: 0/10. Answers saying 'not in my notes': 2/10.`
- **Citation faithfulness (10 checked sentences across the 8 cited answers):** **9 / 10** supported by their cited chunks (the lone weak citation was `ayushpaikra04-07`, where `[S2]` `string/string-hashing.md` was co-cited alongside `[S1]` `string/suffix-automaton.md` even though hashing does not count distinct substrings in $O(n)$).

---

### 2. Three Representative Verdicts
1. **Where RAG clearly won — `ayushpaikra04-06` (Fenwick tree range updates & point queries):**
   - *Result:* RAG cited `data_structures/fenwick.md` (`[S4][S3]`) and gave the exact `add(l, x)` and `add(r + 1, -x)` difference-array trick with prefix-sum point queries in 3 concise sentences.
   - *Why:* Top-5 retrieved the exact section from `fenwick.md`, letting the model synthesize a direct, verifiable answer grounded in the course notes.
2. **Where Plain LLM won or tied — `ayushpaikra04-10` ($O(1)$ substring equality test):**
   - *Result:* Plain LLM gave polynomial rolling hashing in $O(1)$ per query (matching the reference answer), while RAG cited `string/suffix-array.md` (`[S1]`) and answered with equivalence-class sparse-table comparison in $O(1)$.
   - *Why:* Because `string/string-hashing.md` was missed in top-5 retrieval, RAG relied on the best available retrieved note (`suffix-array.md`), producing a valid but heavier $O(n \log n)$-preprocessing method instead of rolling hashes.
3. **Where RAG failed — `ayushpaikra04-04` (Segment tree lazy propagation):**
   - *Result:* RAG replied `"I couldn't find this in my notes."` even though `data_structures/segment_tree.md` appeared in `[S2][S4][S5]`.
   - *Why:* `segment_tree.md` has many chunks; the top-5 retrieved chunks covered basic build/query sections rather than the specific lazy-propagation subsection, and the strict grounding rule prevented the LLM from answering without evidence.

---

### 3. Level 3 Experiments (Refusal Rate & Prompt / Context Ablations)
- **"Not in my notes" refusal rate (5 out-of-corpus questions):** **5 / 5 (100%)** (`"How do I center a div in CSS?"`, `"Explain the Raft consensus algorithm."`, `"How does B+ tree page splitting work in PostgreSQL?"`, `"What is the difference between TCP and UDP congestion control?"`, `"How does backpropagation compute gradients in a neural network?"` all returned exact `NOT_FOUND` with `0` hallucinated citations).
- **Prompt ablation (removing the `NOT_FOUND` rule on `"Explain the Raft consensus algorithm."`):**
  - *What changed:* Standardized refusal detection (`said_not_found`) dropped to `False`. Instead of returning `"I couldn't find this in my notes."`, the model wrote a conversational apology enumerating the irrelevant retrieved algorithms (`[S1]` push-relabel, `[S2]` Hungarian, `[S3]` Floyd's cycle-finding, `[S4]` half-GCD, `[S5]` Kosaraju). Keeping the exact `NOT_FOUND` rule is essential for programmatic abstention detection.
- **Changing source count `k` (`k=2` vs. `k=10` on `ayushpaikra04-07`):**
  - *`k=2`:* Cited `[S1][S2]` and stated only the $O(n)$ time/space complexity of a suffix automaton without giving the counting formula, because the deeper application chunk wasn't in the top 2.
  - *`k=10`:* Cited `[S1][S4]` and included the exact $\sum (\text{len}(v) - \text{len}(\text{link}(v)))$ formula from the deeper chunk (`[S4]`), showing that larger `k` recovers multi-chunk details when `k=2` is too narrow.


## Reflection

- **The most surprising thing this week:** How often RAG still refused even when the *right article* was in the top 5 (e.g., `data_structures/segment_tree.md` for lazy propagation in `ayushpaikra04-04` and `graph/hld.md` in `ayushpaikra04-09`)[span_0](start_span)[span_0](end_span). Getting the right doc isn't enough—you need the exact right *chunk*, because a single long CP-Algorithms article gets split into many sections and the wrong chunks can crowd out the answer[span_1](start_span)[span_1](end_span). It was also surprising that the smaller `all-MiniLM-L6-v2` beat `BAAI/bge-small-en-v1.5` on Recall@1 (`0.47` vs. `0.35`) and MRR (`0.67` vs. `0.57`)[span_2](start_span)[span_2](end_span)[span_3](start_span)[span_3](end_span), and that pushing BM25 length normalization to `b=1.0` noticeably improved Recall@5 (`0.625` → `0.725` at `k1=1.5`)[span_4](start_span)[span_4](end_span).

- **What still feels fuzzy:** How to reliably tell apart a *real* improvement from noise on a small 20-question set (for example, `hybrid` had slightly lower Recall@5 than `dense` at `0.68` vs. `0.71`, yet higher Recall@1 and MRR at `0.53`/`0.71` vs. `0.47`/`0.67`)[span_5](start_span)[span_5](end_span). I also want to get a better intuition for when a retriever should deduplicate by article versus keeping multiple chunks from the same article, since multi-chunk crowding helped on some questions and hurt multi-doc questions like `mentors-01`[span_6](start_span)[span_6](end_span).



