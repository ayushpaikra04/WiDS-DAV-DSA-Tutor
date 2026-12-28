# Week 1 Report: Ayush Painkra (ayushpaikra04)

## Setup
- LLM: Google Gemini (`gemini 3.8 flash`)
- Embeddings: `sentence-transformers/all-MiniLM-L6-v2`
- Levels done: T0-T5 (1-2-3)

## Task 0: First LLM call
- Hallucination caught: Asked about max states in a suffix automaton. Model said `2n - 1` for all `n >= 1`, writing `1 + 1 + 2(n - 1) = 2n - 1`. That's wrong for `n = 1` (there are 2 states, not 1); `2n - 1` only holds for `n >= 2`.
- System prompt: Tutor prompt gave a short 4-sentence answer with `"RADAR"`. Pirate prompt gave a long dramatic guide full of metaphors.
- Level 3: Added backoff retries (5s, 10s, 20s) and logging in `tutor/llm.py`, which actually triggered when I hit a 429 rate limit. Even at `temp=0.0`, wording shifted a little across runs, though it stayed much more consistent than `1.0`.

## Task 1: Corpus and chunking
| | fixed-size | heading-based |
|---|---|---|
| chunks | 1858 | 1124 |
| min / median / max | 108 / 1000 / 1000 | 62 / 1193 / 7061 |

- Bad fixed chunks: `dijkstra` chunk 0 mixed the intro with `## Algorithm` and cut mid-sentence. `sparse table` started mid-word and split a link in half.
- Design choice: `min_chars=300`, `max_chars=2500`, splitting by paragraph blocks so tiny intros merge and code blocks don't get cut in half.

## Task 2: BM25
- Worked example (`["negative", "weights"]`): `idf` = `0.9808` and `0.4700`, scores = `[0.963, 1.039, 0.0]` (Doc 1 wins).
- Worked well: `"fenwick tree prefix sum"` (all top 5 from `fenwick.md`) and `"dijkstra shortest path"` (`dijkstra.md#3` at #1).
- Failed: `"how do I order tasks so each comes after the ones it depends on"` (missed `topological-sort.md`, no keyword) and `"can I paint a graph with two colours"` (`tree_painting.md` crowded #1-#3, `bipartite-check.md` dropped to #4).
- Level 3: NumPy inverted index sped up 500 queries from `200.82 ms` to `73.39 ms` (~2.74x faster). Matches `rank_bm25.BM25Okapi` top-5 on 4/5 queries; our `ln(1 + ...)` keeps IDF positive.

## Task 3: Embeddings
- Cosine similarity: `"Dijkstra's algorithm"` vs `"shortest route when roads have costs"` = `0.5142`, vs `"segment tree"` = `0.3421`, `"paint a graph with two colours"` vs `"bipartite graph check"` = `0.3232`.
- BM25 wins on exact names (`"fenwick"`, `"dijkstra"`). Embeddings win on paraphrases. Hybrid RRF combines ranks (`1 / (60 + rank)`) instead of raw scores because BM25 is unbounded while cosine is in `[-1, 1]`.
- On `"paint a graph with two colours"`, both BM25 and dense put `tree_painting.md` first, while hybrid RRF moved `bipartite-check.md` up to #2 and #3.
- Level 3: Caching the `(1124, 384)` matrix to `.npy` cut load time from ~3.1s to <1ms.

## Task 4: Evaluation (20 questions, heading-based corpus)
| retriever | R@1 | R@3 | R@5 | R@10 | MRR |
|---|---|---|---|---|---|
| bm25 | 0.42 | 0.56 | 0.62 | 0.74 | 0.61 |
| dense | 0.47 | 0.59 | 0.71 | 0.86 | 0.67 |
| hybrid | 0.53 | 0.63 | 0.68 | 0.88 | 0.71 |

On my 10 questions: hybrid got `0.55` R@1, `0.70` R@5, `0.90` R@10, `0.70` MRR.

- Main misses (5 analyzed): `ayushpaikra04-08` (bridges, avoided the word `"bridge"` so all 3 missed), `ayushpaikra04-05` (`a^b mod m`, BM25 missed), `ayushpaikra04-09` (HLD, dense distracted by `"segment tree"`), `ayushpaikra04-10` (string hashing, BM25/hybrid crowded out by other string docs), `mentors-01` (multiple `bellman_ford.md` chunks pushed `dijkstra.md` out of top 5).
- Level 3 experiments:
  - Chunking: heading-based beat fixed-size on R@10 (`0.88` vs `0.78` hybrid) and kept code intact.
  - Model: `all-MiniLM-L6-v2` beat `BAAI/bge-small-en-v1.5` on R@1 (`0.47` vs `0.35`) and MRR (`0.67` vs `0.57`).
  - BM25 tuning: `b=1.0` helped most (`k1=1.5, b=1.0` raised R@5 from `0.625` to `0.725`).
- Miss breakdown (Hybrid, 9 top-5 misses): nearby algorithm distractor (4/9), same-article crowding (3/9), no-keyword mismatch (2/9).
- Pick: Hybrid RRF (`BM25` with `b=1.0` + `MiniLM`) on the heading-based corpus.

## Task 5: RAG with Citations (`ayushpaikra04.jsonl`, Hybrid, `k=5`)
- Result: 8/10 answers had citations, 0/10 fake citations, 2/10 said `"not in my notes"`. 9/10 checked sentences matched their cited chunk (weak one: `ayushpaikra04-07`, cited `string-hashing.md` alongside `suffix-automaton.md`).
- Examples:
  - Won: `ayushpaikra04-06` (Fenwick range updates). It pulled `fenwick.md` and gave the exact `add(l, x) / add(r+1, -x)` trick.
  - Plain LLM better: `ayushpaikra04-10` (substring equality). It missed `string-hashing.md`, so RAG used `suffix-array.md` instead.
  - Missed: `ayushpaikra04-04` (lazy propagation). It refused even though `segment_tree.md` was in top 5, just wrong chunks.
- Level 3: Refused 5/5 out-of-corpus questions with `NOT_FOUND`. Removing the `NOT_FOUND` rule made it ramble about irrelevant docs instead. Raising `k` from `2` to `10` on `ayushpaikra04-07` brought in the chunk with the actual counting formula.

## Reflection
- Most surprising: RAG still refused on lazy propagation even when `segment_tree.md` was in the top 5. Getting the right article isn't enough if the exact chunk isn't retrieved.
- Still fuzzy: Telling real gains from noise on only 20 questions, and when to deduplicate chunks from the same article.
