# Long documents (10-K): the sample answer key

Facts found under the right relation, out of the 496 in the sample answer key in kgspin-examples
(<https://github.com/kgspin/kgspin-examples>, `extract-demo/answer-keys/`), across eight public 10-K filings. Each LLM
count comes from **one run** and varies from run to run.

| Pipeline | Llama 3.3 70B (DeepInfra, fp8), one run | Llama 3.1 8B (DeepInfra, fp8), one run |
|---|---|---|
| KGSpin deterministic (no LLM) | 207 | 207 (no LLM) |
| KGSpin agentic | 166 | 31 |
| HippoRAG 2, its predicates mapped onto the six relations (85 phrases) | 186 | 123 |

The counts for each filing of the 8B runs, and the commands to repeat them, are in kgspin-examples:
`extract-demo/docs/ten-k-llm-runs.md`, section "Our runs". For the 70B runs it gives the totals only.

## KGSpin deterministic

KGSpin deterministic ran four deterministic flows: `discovery_deep`, `fan_out_deep`, `discovery_rapid` and
`fan_out_rapid`. For each filing, the four graphs were combined into one. It used kgspin-core v0.3.0 and the finance
example bundle v6.3.48, and found **207 facts under the right relation** (scored with `demo.py score --gold`, exact
names).

This is the figure our talk showed, from the same graph: the same 3,179 edges.

*2026-12-12:* `demo.py` now drops trademark signs (™ ® ℠ © ℗) from names. It used to spell ™ out as the letters "TM",
so "Intel® Arc™" became `intel arctm` and missed the key's "Intel Arc"; this page first showed 206 (INTC 45). Every
other count on this page was rebuilt and scored again with the changed `demo.py`, and none moved.

| Filing | Facts | Found |
|---|---|---|
| BC | 22 | 5 |
| INTC | 100 | 46 |
| BWA | 26 | 17 |
| FENC | 19 | 8 |
| WDAY | 60 | 14 |
| AXON | 167 | 90 |
| ARES | 37 | 11 |
| APGE | 65 | 16 |
| **Total** | **496** | **207** |

- **Your text will differ.** Your own copy of a filing's text will differ from ours. We have not measured how much
  this changes the count.
- **Combining the four flows has no public command yet.** `demo.py extract` runs one flow, or the two deep flows
  together (`--flow both`).
- **No LLM is called.** The pipeline runs GLiNER, a relation model and spaCy on your machine, which downloads about
  3.4 GB of models on the first run. Two runs give the same graph.

## How to read the table

- **Matching rule.** A fact counts when an edge has the same relation and both names match after case and accent
  folding (trademark signs dropped), in either direction.
- **In-sample.** KGSpin's bundle was fitted on these filings, and its agentic prompt examples come from them. KGSpin's
  scores on this key are in-sample.
- **More than the model changed between the two columns.**
  - The 70B agentic run used a copy of the bundle with prompt examples from other companies. The 8B run used the
    public bundle, whose examples come from these filings.
  - In-sample examples would normally help, so the examples do not explain away the lower 8B count.
  - Llama 3.1 and 3.3 differ in release and training as well as size.
  - These runs do not show how much of the difference is due to the model and how much to the examples.
- **How the 8B model was chosen:** it was the cheapest model whose replies HippoRAG 2's parser can read. The parser is
  unchanged, except that it uses `ast.literal_eval` instead of `eval`.
  - With that model, 40 of KGSpin agentic's 366 windows returned JSON that did not parse. Each was scored as empty.
- **HippoRAG 2 depends on the map.** It has no schema of its own. The 85 phrases map its free-text predicates onto
  the six relations (`extract-demo/answer-keys/predicate-map.json` in kgspin-examples).
  - The map was written from the bundle's relation definitions before any scoring. No answer-key fact or extraction
    output was consulted.
  - Scored on its own predicate strings, the 8B run finds 27 facts; with the map, 123.
- **Cost and time of the 8B runs** on the eight filings, from tokens × list price (USD 0.02 / 0.04 per million tokens):

  | Pipeline | Cost (USD) | Time per filing |
  |---|---|---|
  | HippoRAG 2 | 0.26 | 14–41 min |
  | KGSpin agentic | 0.25 | 1.7–3.2 h |

## Time per filing (added 2026-12-12)

Measured one filing at a time on one machine: a Mac mini, Apple M6, 12 cores, 24 GB. KGSpin deterministic was timed
on 2026-12-12 with the same public code and bundle as the 207 run (kgspin-core `e9447a0f`, kgspin-blueprint
`8d4dd02b`, kgspin-examples `ee1cd76b`). Per filing it ran the three public extract commands in turn; the first runs
the two deep flows side by side. They produced the same per-flow graphs as the 207 run. Combining those graphs into
one per filing is the step that still has no public command (see above). The LLM times come from the 8B runs'
records; they depend on the provider's speed on the day, so tokens are given too.

| Filing | KGSpin deterministic (no LLM) | HippoRAG 2, Llama 3.1 8B | KGSpin agentic, Llama 3.1 8B |
|---|---|---|---|
| ARES | 14.1 min | 41.3 min | 2.1 h |
| AXON | 9.3 min | not recorded | 2.9 h |
| FENC | 8.2 min | 32.1 min | 1.7 h |
| INTC | 8.1 min | 31.8 min | 2.6 h |
| APGE | 8.0 min | not recorded | 1.8 h |
| BWA | 7.0 min | 27.5 min | 3.2 h |
| BC | 5.3 min | not recorded | 2.5 h |
| WDAY | 5.1 min | 13.8 min | 2.3 h |

- Tokens per filing: KGSpin deterministic none; HippoRAG 2 0.6 to 1.7 million; KGSpin agentic 0.7 to 1.6 million.
- KGSpin agentic's long times follow from Llama 3.1 8B's long replies, about 13,000 output tokens per call.

## Precision on a sample (added 2026-12-12, corrected the same day)

The counts above are recall: facts in the key that a graph found. This check asks the other question: of the edges a
graph holds, how many does their own sentence support? It covers the **seven filings other than Axon**; see note 1.

| Pipeline | Correct / judged | Precision | 95% interval |
|---|---|---|---|
| KGSpin deterministic (the 207 graphs) | 31 / 58 | 53% | 41–66% |
| KGSpin agentic, Llama 3.3 70B | 15 / 52 | 29% | 18–42% |
| HippoRAG 2, Llama 3.3 70B, predicates mapped | 15 / 56 | 27% | 17–40% |

- **Sample:** 60 edges per pipeline, drawn at random (seed 202612122, the second draw; the first, seed 20261212, is
  withdrawn, see note 1) from that pipeline's graphs over the seven filings, mixed together with the pipeline hidden.
  Ambiguous edges (2, 8 and 4) are left out of the counts.
- **Judging:** each edge against its own source sentence only (up to 1,500 characters), by AI reviewers with a
  written rubric, one pass. Read as direction, not as a benchmark result.
- **Rules:** `offers` needs a named product, service or brand (drug candidates count, as in the key); direction
  matters except for `competes_with`; members of one competitor list compete with each other, as in the key.
- The most common error in all three: an edge whose ends are not what the relation needs, such as a segment, a
  financial metric, a regulator or a security named as a company or an offering.
- Every edge, its sentence, the verdict and the reason: `precision-sample-20261212.json`.

**Notes**
1. **Why Axon is left out.** Axon's 10-K names 113 competitors in one sentence. Under the rule that members of one
   competitor list compete with each other, that sentence alone yields 2,278 of KGSpin deterministic's 3,179 edges
   (Axon in total: 2,457). A random draw over all eight filings is therefore mostly that one list: in a first draw of
   50 edges (now withdrawn), 40 of KGSpin deterministic's came from it, all correct, and the pipeline read 90%. That
   figure describes one list, not the engine, so Axon is set aside as an outlier and kept out of the table.
   Axon's facts still count in the recall table above.
2. **The talk (2026-12-09) reported about a third** for both schema pipelines, also outside Axon. That read used a
   different draw and reader, and counted two companies in the same competitor list as wrong. This page counts them
   as right, as the key does.
