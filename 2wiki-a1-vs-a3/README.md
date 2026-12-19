# 2WikiMultihopQA: our graph against HippoRAG 2's own graph, retrieval only

HippoRAG 2 retrieves over two graphs: our deterministic graph, built by kgspin-core with no LLM, and its own
LLM-built graph. The questions are the same, and everything after the graph is unchanged.

**Recall@5 on the 578 non-temporal questions:**

| graph | Recall@5 |
|---|---|
| dense retrieval alone | 76.6 |
| HippoRAG 2's own graph | 89.4 (second build: 89.5) |
| **ours** | **86.4** |
| ours, earlier configuration without the title | 85.2 |

**Versions these results were produced with:** kgspin-core `v0.3.0`, kgspin-errors `v0.1.0`, kgspin-interface
`v0.59.0`; bundles, genre and flows from kgspin-blueprint `v0.1.0` (86.4 row: `twowiki-sr.v6.3.48.compiled.json`,
sha256 `8bc156ab…`; 85.2 row: `twowiki.v6.3.48.compiled.json`, sha256 `773125b1…`); data: Hugging Face
`osunlp/HippoRAG_2` at revision `5ec05b38…`; comparison system: HippoRAG 2.0.0a4. Later releases may give slightly
different results; to reproduce these numbers, use these versions (`REPRODUCE.md`).

`RESULTS.md` has the full results.

## Files

| file | what it is |
|---|---|
| `RESULTS.md` | **the results:** <ul><li>the comparison and its intervals;</li><li>recall at every k;</li><li>one pipeline or both;</li><li>temporal questions;</li><li>the coverage split;</li><li>the graphs;</li><li>where the earlier configuration lost passages;</li><li>variance;</li><li>checks;</li><li>published rows;</li><li>deviations</li></ul> |
| `METHODOLOGY.md` | how every row was produced, for an outside reader to audit: data, rows, pipeline, fact filter, metric and intervals, what was fixed when, variance, in-sample status, limitations, cost and time |
| `REPRODUCE.md` | the steps to reproduce each row from public software and data, with one known difference (the surname alias) and the one row (85.2) we have not re-run from the public files |
| `design/README.md` | the benchmark's design (the questions, the metric, the comparison system), with the sha256 of each document |
| `tables/t1`–`t12` (CSV) | the tables behind the cost, reproducibility and gap numbers, described below |
| `determinism/a1-graph-hashes.json` | our graph's hashes and set comparisons for the earlier configuration: two builds of the scored engine, and the rebuild on the engine commit the graph was built on (`c6f8c7cc`, in our private history; see `REPRODUCE.md`) |
| `code/convert_to_openie.py` | converts our merged graph into HippoRAG 2's OpenIE input. It reproduces both scored inputs byte for byte. |
| `code/run_retrieval_only.py` | HippoRAG 2.0.0a4 index and retrieve with the pinned settings, no answer reading. Endpoint, models and provider pin are options; defaults are our runs' values. Run from this repository in the smoke test, and once in full on the 86.4 row (`PROVING-RUN.md`: Recall@5 86.38, as published). |
| `code/score_recall.py` | Recall@k and the paired per-question bootstrap |
| `code/make_docs.py` | builds kgspin-core's `docs.json` and the passage files for step 2, with the subject check |
| `code/modal_retrieval.py` | runs `run_retrieval_only.py` on one hosted GPU with Modal, for readers without one |
| `code/requirements-hipporag-*.txt` | the hash-locked HippoRAG 2.0.0a4 environment (a plain `pip install` of it fails) |
| `code/smoke/` | the smoke test: the subset selector and `smoke.sh` |
| `SMOKE.md` | the smoke test's outcome and its findings |
| `PROVING-RUN.md` | one full run of the public retrieval and scoring code on the 86.4 row: Recall@5 86.38 on the 578, as published |

**The tables.** In them:
- "A1" is our graph in the earlier configuration;
- "A3" is HippoRAG 2's own graph;
- "as billed" is what the cloud provider charged for the reservation;
- "at cores used" (right-sized) is the same work priced at the cores and memory actually used.

| table | content |
|---|---|
| t1 | A1's compute as billed by the cloud provider, per pipeline and build |
| t2 | cost by stage (build, index, query) per approach, as billed |
| t3 | wall time to build |
| t4 | what a second build costs and what it gives; for A3, the overlap of two full builds |
| t5 | linear scaling to 100,000 and 1,000,000 passages |
| t6 | costs left out of the tables, and why |
| t7 | where A1 loses and wins passages, by the state of the second hop's link in A1's graph |
| t8 | build cost as billed and at cores used, and A3 at three LLM prices |
| t9 | A1 per-passage timing on one host |
| t10 | every retrieval run behind a published row: date, stage wall times, fact-filter calls and USD, dense fallback, Recall@5. `gpu_peak_mem_gb` is the recorded peak of memory PyTorch allocated in the run's process (`torch.cuda.max_memory_allocated`), not the allocator's reserved ceiling or the card's total use. It is the same, 27.638, for every run that embedded the 6,119 passages, which sets the peak; the 18.17 rows reused stored passage embeddings |
| t11 | what was fixed or known at each date, and where it is recorded |
| t12 | Recall@5 and Recall@2 per row with a 95% per-question bootstrap interval |

## How the numbers were produced

**Data:**
- HippoRAG 2's 2Wiki questions and corpus, at a pinned dataset revision.
- The 578 non-temporal questions are the main set.

**Graphs:**
- **Ours:** kgspin-core with the 2Wiki bundle v8b-sr. Each passage's title is its subject, and 12 self-reference
  words stand for it. Two pipelines are merged and converted with `code/convert_to_openie.py`.
- **HippoRAG 2's:** its own OpenIE, with Llama 3.3 70B Instruct.

**Retrieval:**
- HippoRAG 2.0.0a4, unmodified apart from one parse change, indexing with NV-Embed-v2 on one L40S GPU.
- Its own query-time fact filter (Llama 3.3 70B Instruct) and retrieval, with no answer reading.

**Scoring:**
- Recall@k as HippoRAG 2 defines it, checked against HippoRAG 2's own pooled numbers to 4 decimals.
- A paired per-question bootstrap.

**What this folder does not contain:** questions, passages, gold answers or gold passages, LLM prompts or responses.
Get 2Wiki from the dataset named in `REPRODUCE.md`.
