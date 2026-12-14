# 2WikiMultiHopQA retrieval: an LLM-built graph held to our schema

This row asks: what does HippoRAG 2 retrieve if the graph is built by an LLM, but held to the same schema as our
deterministic graph? The questions, passages and retrieval are the same as the rows in `../2wiki-a1-vs-a3/`. Only the
graph changes. It was run once, as fixed before the run, and is reported as it fell.

**The headline result is unchanged:** our deterministic graph, Recall@5 86.4 on the 578 non-temporal questions
(`../2wiki-a1-vs-a3/RESULTS.md`). This row is reported beside it. It is one run of a sampled LLM, built on a bundle
chosen in-sample (`METHODOLOGY.md`, sections 5 and 6).

## Result

Recall@5 on the 578 non-temporal questions, each with its 95% interval (per question, 10,000 bootstrap resamples,
seed 20261128, percentile):

| graph HippoRAG 2 retrieves over | Recall@5 (95% interval) |
|---|---|
| none: dense retrieval alone | 76.6 (74.5 to 78.6) |
| our deterministic graph (the headline) | 86.4 (84.6 to 88.2) |
| HippoRAG 2's own graph | 89.4 (87.7 to 91.0) |
| **LLM-built graph held to our schema (this row)** | **89.8 (88.2 to 91.4)** |

The three comparison rows were recomputed by the same scoring code, which refused to score unless they came out at
76.6, 86.4 and 89.4. That check was in our private scoring harness; the published `score_recall.py` does not have
it.

**This row minus each of the others,** paired per question, on the 578:

| comparison | Recall@5 difference (95% interval) | better / worse / tied | Recall@2 difference (95% interval) |
|---|---|---|---|
| this row − dense | +13.24 (11.46 to 15.05) | 167 / 4 / 407 | +10.03 (7.92 to 12.15) |
| this row − our deterministic graph | +3.42 (1.73 to 5.15) | 81 / 36 / 461 | +3.76 (1.82 to 5.80) |
| this row − HippoRAG 2's graph | +0.43 (−1.25 to 2.16) | 60 / 52 / 466 | −0.99 (−2.98 to 0.99) |

**Read it as:** above our deterministic graph, with an interval that excludes zero; level with HippoRAG 2's own
graph, with an interval that includes zero on both measures.

**Recall@2 on the 578:** this row 78.4 (76.3 to 80.5); our deterministic graph 74.6; HippoRAG 2's graph 79.4;
dense 68.3.

**All 1,000 questions** (temporal ones included), Recall@5: this row 90.6 (89.5 to 91.7); our deterministic graph
86.8; HippoRAG 2's graph 89.9; dense 76.5. Paired: +3.80 (2.65 to 4.95) against our deterministic graph, +0.65
(−0.53 to 1.77) against HippoRAG 2's graph. Recall@2 on the 1,000: 75.4 (73.8 to 77.1).

## The graph

| | this row | our deterministic graph | HippoRAG 2's graph |
|---|---|---|---|
| triples in the OpenIE file HippoRAG ingests | 18,300 | 22,220 | 63,989 |
| nodes (distinct normalised entity strings) | 16,911 | 16,869 | 40,664 |
| relation names used | 26: every one the bundle declares | | open (not held to a schema) |
| edges whose quoted evidence failed the engine's check, kept | 4,201 of 18,300 (23.0%) | n/a | n/a |
| passages without a triple | 696 | 1,066 | |
| passages the engine refused, then re-ran without a subject | 135 (2.2%) | 322 and 139 (one count per pipeline) | n/a |
| passages still refused after the second pass | 0 | 0 | n/a |
| LLM replies the engine could not read (passage kept with no relations from that call) | 111 of 6,446 (1.7%) | n/a | |
| fallback to dense retrieval, of 1,000 questions | 267 | 423 | 217 |

## Cost and time

| item | value |
|---|---|
| building the graph: LLM calls | 6,446 (6,309 first pass, 137 second pass), all served by DeepInfra |
| building the graph: USD | 4.12 |
| building the graph: wall time | 8.7 h, 8 to 16 processes at once |
| index and retrieval: one NVIDIA L40S on Modal | 1,351 s; USD 0.85 |
| fact filter (LLM calls, 1,000 questions) | USD 2.07 |

Limits set before the run: USD 8.00 for the extraction and the fact filter together (USD 6.19 used), and USD 1.00
of cloud GPU for retrieval. The GPU cost is the change in the Modal account's billed total across the run.

`METHODOLOGY.md` describes how the row was produced, what was fixed beforehand, and what the result does not show.

## Files

| file | what it is |
|---|---|
| `METHODOLOGY.md` | how this row was produced |
| `PLAN.md` | the plan as frozen before the run, cleaned of internal names and paths (the frozen file's sha256 is in it) |
| `code/run_llm_under_schema.py` | the public runner for the extraction: parallel, second pass, resumable |
| `graph/graph.tar.gz` | the graph: one file per passage, `graph/<chunk key>-output.json`, in the form `../2wiki-a1-vs-a3/code/convert_to_openie.py` reads (below) |
| `graph/run-header.json` | the run's record: engine, bundle, flow, model and provider, calls, refusals, cost |
| `graph/LICENSE-graph.md` | the graph's licence: CC BY-SA 4.0, crediting Wikipedia and 2WikiMultiHopQA; Built with Llama |

**The graph files.** Each holds the passage's chunk key (HippoRAG's own, `"chunk-" + md5(f"{title}\n{text}")`),
which pass produced it, the admitted entities (`surface`, `object_id`, `type`) and the relations (`subject`,
`predicate`, `object` as object ids, and `evidence_check`: `verified` or `unverified`). They hold no passage text
and no LLM reply. Converted with the passages of HippoRAG 2's corpus:

    mkdir g && tar -xzf graph/graph.tar.gz -C g
    python ../2wiki-a1-vs-a3/code/convert_to_openie.py --passages passages.jsonl --flow g/graph \
        --out save/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json

this gives the OpenIE file the row was scored on, byte for byte: sha256
`32a91a35d8a7682a1c72a2f6896e4b5b2613e125832a6ce7d93442b95b7883e5` (6,119 passages, 18,300 triples). Step 4 of
`../2wiki-a1-vs-a3/REPRODUCE.md` then runs retrieval on it.
