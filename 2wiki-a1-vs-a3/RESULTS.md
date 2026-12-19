# 2WikiMultihopQA retrieval: our graph against HippoRAG 2's own graph

**Retrieval only.** No answers were generated and no EM/F1 is reported.

## Result

Recall@5 on the 578 non-temporal questions:

| graph HippoRAG 2 retrieves over | Recall@5 |
|---|---|
| none: dense passage retrieval alone (NV-Embed-v2) | 76.6 |
| **HippoRAG 2's own graph** (its OpenIE, Llama 3.3 70B Instruct) | **89.4** (second build: 89.5) |
| **our graph** (kgspin-core, no LLM; each passage's title as its subject, plus 12 self-reference words) | **86.4** |
| our graph, earlier configuration without the title | 85.2 |
| an LLM-built graph held to our schema (one run; `../2wiki-llm-under-schema/`) | 89.8 |

**Versions these results were produced with:** kgspin-core `v0.3.0`, kgspin-errors `v0.1.0`, kgspin-interface
`v0.59.0`; bundles, genre and flows from kgspin-blueprint `v0.1.0` (86.4 row: `twowiki-sr.v6.3.48.compiled.json`,
sha256 `8bc156ab…`; 85.2 row: `twowiki.v6.3.48.compiled.json`, sha256 `773125b1…`); data: Hugging Face
`osunlp/HippoRAG_2` at revision `5ec05b38…`; comparison system: HippoRAG 2.0.0a4. Later releases may give slightly
different results; to reproduce these numbers, use these versions (`REPRODUCE.md`).

Our graph trails HippoRAG 2's own graph by 3.0 points at Recall@5. In the paired bootstrap below, the interval is
−4.8 to −1.3, so it excludes zero.

**Beside it, an LLM-built graph held to the same schema** (`../2wiki-llm-under-schema/`). The same bundle, passages,
subjects, conversion and retrieval, with the graph built by Llama 3.3 70B Instruct through kgspin-core's LLM flow
instead of the two deterministic pipelines. Recall@5 89.8 (88.2 to 91.4) on the 578:
- against our graph: +3.42 (1.73 to 5.15), 81 better / 36 worse / 461 tied;
- against HippoRAG 2's own graph: +0.43 (−1.25 to 2.16), 60 / 52 / 466, an interval that includes zero.

It is one run of a sampled LLM with no seed, so a rebuild would give a different graph; its interval covers the
questions, not a rebuild. It uses the same in-sample bundle as our graph. Our deterministic graph stays the headline
row: it is the one built with no LLM, identical on every build.

## What was compared

| graph | what it is |
|---|---|
| **ours** | kgspin-core with the 2Wiki bundle v8b-sr, two extraction pipelines (`discovery_deep`, `fan_out_deep`) merged per passage, converted into HippoRAG 2's OpenIE input (`code/convert_to_openie.py`). No LLM, CPU only. |
| **ours, earlier configuration** | the same, with bundle v8b (no self-reference words) and no subject passed |
| **HippoRAG 2's own graph** | HippoRAG 2's OpenIE with Llama 3.3 70B Instruct (DeepInfra, fp8) |
| dense | NV-Embed-v2 passage retrieval alone; a reference line, not a graph |

**What the title configuration changes** (one switch against the earlier configuration):
- **The subject.** Each passage's title, minus a trailing parenthetical, is passed to the engine as the passage's
  subject. Person titles of two or more words also carry their last word as an alias.
- **The self-reference words.** The bundle adds 12 of them: *he*, *she*, *his*, *her*, *him*, *the film*,
  *the album*, *the song*, *the band*, *the series*, *the novel*, *the company*. Each stands for the passage's
  subject.
- **Fallbacks:**
  - A passage whose text does not write the title or its alias, by core's own matcher, runs with no subject: 1,419 of
    6,119.
  - A passage the engine refuses with the title is run again with no subject: 322 in `discovery_deep` and 139 in
    `fan_out_deep`. None was still refused after that.

**Everything after the graph is identical and unmodified HippoRAG 2.0.0a4:**
- indexing with NV-Embed-v2;
- the query-time fact filter (Llama 3.3 70B Instruct);
- the personalized-PageRank retrieval;
- its own fallback to dense passage retrieval when the filter keeps no fact.

**Questions:** HippoRAG 2's 1,000 2WikiMultihopQA questions over its 6,119-passage corpus. The main set is the 578
non-temporal questions. A question is temporal if any of its evidence triples has relation date of birth, date of
death, publication date or inception (422 of the 1,000).

## Paired comparison

Per question, 10,000 bootstrap resamples, seed 20261128, percentile interval, on the 578:

| comparison | Recall@5: difference (95% interval) | better / worse / tied | Recall@2: difference (95% interval) |
|---|---|---|---|
| **ours − HippoRAG 2's graph** | **−2.98 (−4.76 to −1.25)** | 40 / 78 / 460 | −4.76 (−6.66 to −2.90) |
| ours − HippoRAG 2's second build | −3.11 (−4.89 to −1.38) | 37 / 76 / 465 | |
| ours − earlier configuration | +1.21 (0.30 to 2.16) | 24 / 9 / 545 | +2.03 (0.87 to 3.20) |
| earlier configuration − HippoRAG 2's graph | −4.20 (−5.93 to −2.55) | 34 / 86 / 458 | −6.79 (−8.78 to −4.80) |

## Recall on the 578, every k

| graph | Recall@1 | Recall@2 | Recall@5 | Recall@10 | Recall@20 |
|---|---|---|---|---|---|
| HippoRAG 2's own graph | 47.0 | 79.4 | 89.4 | 92.7 | 95.4 |
| HippoRAG 2's own graph, second build | | 78.6 | 89.5 | | |
| **ours** | 46.3 | 74.6 | **86.4** | 90.6 | 92.8 |
| ours, earlier configuration | 45.3 | 72.6 | 85.2 | 89.1 | 91.6 |
| dense (NV-Embed-v2) | 47.5 | 68.3 | 76.6 | 81.8 | 85.3 |
| LLM-built graph held to our schema (one run) | | 78.4 | 89.8 | | |

## One pipeline or both

Our graph in the title configuration, Recall@5 on the 578:

| pipelines | Recall@5 |
|---|---|
| `fan_out_deep` alone | 85.29 |
| `discovery_deep` alone | 83.95 |
| **both, merged** | **86.38** |

## Temporal questions and all 1,000 (outside the main set)

| split | n | ours R@5 | earlier R@5 | HippoRAG R@5 | dense R@5 | ours − HippoRAG at R@5 (95%) |
|---|---|---|---|---|---|---|
| non-temporal (main set) | 578 | 86.38 | 85.16 | 89.36 | 76.56 | **−2.98 (−4.76 to −1.25)** |
| temporal | 422 | 87.32 | 86.32 | 90.70 | 76.48 | −3.38 (−4.98 to −1.90) |
| all | 1,000 | 86.78 | 85.65 | 89.92 | 76.53 | −3.15 (−4.35 to −1.95) |

| split | ours R@2 | earlier R@2 | HippoRAG R@2 | dense R@2 | ours − HippoRAG at R@2 (95%) |
|---|---|---|---|---|---|
| non-temporal (main set) | 74.61 | 72.58 | 79.37 | 68.34 | −4.76 (−6.66 to −2.90) |
| temporal | 69.31 | 68.96 | 70.26 | 70.02 | −0.95 (−2.25 to 0.36) |
| all | 72.38 | 71.05 | 75.53 | 69.05 | −3.15 (−4.40 to −1.90) |

**Fallback to dense retrieval** (the fact filter kept no fact), of 1,000 questions:
- ours: 423;
- earlier configuration: 467;
- HippoRAG 2's graph: 217, and 213 in its second build.

This is a measurement, not a cause.

## By coverage of the bundle's schema

The rule is in `design/`. Each question's relations are classed by how
well the bundle recovers them on its own TRAINING data:
- a predicate is *covered* if it has at least 10 facts in the data the bundle was fitted on, and the bundle recovers at least 0.30 of them;
- a question is *covered* if all its relations are, *not covered* if none is, and *partly covered* otherwise.

| graph | bucket | n | Recall@2 | Recall@5 | Recall@10 | vs HippoRAG at Recall@5: better / worse / tied |
|---|---|---|---|---|---|---|
| HippoRAG 2's graph | covered | 197 | 81.6 | 93.2 | 95.3 | (base) |
| HippoRAG 2's graph | partly covered | 177 | 78.2 | 87.8 | 90.4 | (base) |
| HippoRAG 2's graph | not covered | 204 | 78.2 | 87.0 | 92.2 | (base) |
| ours | covered | 197 | 74.5 | 88.5 | 90.9 | +11 / −33 / =153 |
| ours | partly covered | 177 | 75.1 | 85.9 | 89.8 | +21 / −28 / =128 |
| ours | not covered | 204 | 74.3 | 84.8 | 90.9 | +8 / −17 / =179 |
| ours, earlier | covered | 197 | 73.4 | 87.7 | 89.7 | +11 / −36 / =150 |
| ours, earlier | partly covered | 177 | 72.0 | 83.3 | 87.3 | +17 / −33 / =127 |
| ours, earlier | not covered | 204 | 72.3 | 84.3 | 90.0 | +6 / −17 / =181 |
| dense | covered | 197 | 67.8 | 74.1 | 78.2 | +0 / −85 / =112 |
| dense | partly covered | 177 | 64.1 | 73.5 | 78.0 | +1 / −52 / =124 |
| dense | not covered | 204 | 72.5 | 81.6 | 88.7 | +0 / −22 / =182 |

Our graph trails HippoRAG 2's in every bucket, the covered one included (−4.7 points at Recall@5).

## The graphs

| | ours | ours, earlier | HippoRAG 2's graph |
|---|---|---|---|
| triples in the OpenIE file HippoRAG ingests | 22,220 | 18,735 | 63,989 |
| distinct predicates | 23 | 23 | 8,723 |
| nodes (distinct normalised entity strings) | 16,869 | 15,283 | 40,664 |
| passages without a triple | 1,066 | 1,141 | |

After HippoRAG's own normalisation and per-passage de-duplication, HippoRAG's graph has 63,978 triples. Ours are
unchanged.

## Where the earlier configuration lost passages

**Computed from the questions' evidence; it describes the gap.** The breakdown is on
the earlier configuration's graph, against HippoRAG 2's graph, at Recall@5 on the 578. The gap is 53 gold passages:
HippoRAG's top-5 hits minus ours, over 1,228 gold passages. The rows sum to it. Table `t7` has the counts and the
same split on all 1,000.

| class (second hop of a question, in our graph) | passages | our top-5 | HippoRAG top-5 | net passages lost |
|---|---|---|---|---|
| linked: the hop is in our graph under one name | 221 | 78.7% | 72.4% | −14 |
| name: both ends in the graph, under different strings | 119 | 63.9% | 80.7% | +20 |
| missing hop fact, both names in one sentence | 86 | 61.6% | 80.2% | +16 |
| missing hop fact, across sentences | 66 | 37.9% | 65.2% | +18 |
| missing hop fact, object not in the passage text | 13 | 61.5% | 92.3% | +4 |
| hop relation has no bundle predicate | 0 | | | 0 |
| first-hop and unpaired gold passages | 723 | 97.2% | 98.5% | +9 |
| **total** | **1,228** | 84.6% | 88.9% | **53** |

- **Missing hop facts** account for 38 of the 58 passages lost on unlinked second hops, and **names** for 20.
- **Schema breadth** accounts for none of them: every relation that forms a second hop has a bundle predicate. The
  relations without one are all dates, which never form a second hop.
- **Hops stated across sentences** are the costliest: we reach 37.9% of them, HippoRAG 65.2%.
  - The title configuration targets these, since a pronoun or "the film" now stands for the passage's subject.

## Variance

### The query side, on a fixed graph

The fact filter is an LLM call, so it is not byte-repeatable. For each graph, the OpenIE input was held
byte-identical, and indexing, retrieval and the fact filter were re-run three more times. Each re-run started with no
filter cache, so every filter call was made fresh.

| graph | set | scored run | rerun 1 | rerun 2 | rerun 3 | spread |
|---|---|---|---|---|---|---|
| HippoRAG 2's graph | 578 | 89.36 | 89.36 | 89.36 | 89.36 | **0.00** |
| HippoRAG 2's graph | 1,000 | 89.92 | 89.92 | 89.92 | 89.92 | 0.00 |
| ours | 578 | 86.38 | 86.42 | 86.33 | 86.38 | **0.09** |
| ours | 1,000 | 86.78 | 86.83 | 86.75 | 86.78 | 0.08 |

**Top-5 lists identical across all four runs**, of 1,000:
- HippoRAG 2's graph: 992; between any two runs, 995 to 996. The dense fallback is 217 to 218 per run.
- Ours: 991; between any two runs, 993 to 998. The dense fallback is 422 to 425 per run.

**Reading it:** on a fixed graph, the query side moves Recall@5 by at most 0.09 points. That is far below the gaps
above.
- Ours moves slightly and HippoRAG's does not.
- The reason: about 420 of our questions fall back to dense retrieval, against about 217 for HippoRAG, and the fresh
  filter calls tip a few of those either way.

### HippoRAG 2's graph, built a second time

A second full OpenIE build was run with the same model, provider, prompts and settings, and a fresh LLM cache. It was
then scored once.

| graph | Recall@5, 578 | Recall@5, 1,000 | Recall@2, 578 | dense fallback |
|---|---|---|---|---|
| first build (scored) | 89.36 | 89.92 | 79.37 | 217 |
| second build | 89.49 | 89.97 | 78.55 | 213 |

- **Recall@5, second build − first:** +0.13 on the 578 (95% interval −0.78 to 1.04; 17 better, 16 worse, 545
  tied), and +0.05 on the 1,000 (−0.55 to 0.65).
- **Top-5 lists:** only 613 of 1,000 are identical between the two builds, against 992 between filter reruns on one
  build.

**How much the two builds share**, on all 6,119 passages. Strings were normalised with HippoRAG's `text_processing`,
and passages matched by chunk id.

| measure | value |
|---|---|
| distinct triples, Jaccard | **0.549** (44,952 shared, of 63,466 and 63,422) |
| per-passage triple Jaccard | mean 0.621, median 0.625 (quartiles 0.385 to 0.969) |
| passages with an identical triple set | 1,528 of 6,119 (25%) |
| distinct entities, Jaccard | 0.944 (33,871 shared, of 34,872 each) |
| distinct predicates, Jaccard | 0.535 (6,043 shared, of 8,723 and 8,612) |

**Reading it:** HippoRAG 2's graph is not reproducible as a graph. A rebuild shares about 55% of its facts and about
54% of its predicate strings, though 94% of its entities. Its retrieval result is stable.

### Our graph

- **It is deterministic.** Shown for the earlier configuration:
  - Two independent builds of the scored engine, and a third on the engine commit the graph was built on (`c6f8c7cc`), give the
    same graph hash for each pipeline and for the merged graph.
  - Entity and edge Jaccard is 1.0, and 0 of 6,119 passages differ (`determinism/a1-graph-hashes.json`).
  - The rebuild on that commit gave a byte-identical HippoRAG input. Re-scored, it gave Recall@5 85.08 on the
    578 (scored 85.16); the difference comes from the fact filter's fresh calls.
- **The title configuration's input:** `code/convert_to_openie.py` rebuilds it byte for byte from the engine's saved
  outputs (sha256 `951dff55…4950`, 22,220 triples).
- **The published bundle:** the bundle published at kgspin-blueprint tag `v0.1.0` (v8b-sr,
  `twowiki-sr.v6.3.48.compiled.json`, sha256 `8bc156ab…`) is a
  recompile of the benchmarked one (`eec4d2be…`). The two gave identical graphs, in both pipelines, on all 851 2Wiki
  training passages we checked them on.
- **Not measured:** a second full build of the title configuration on the 6,119 passages.

## Checks

- Every graph carries the same 1,000 questions with the same gold passages.
- Our Recall@1/2/5/10/20 over all 1,000 equals HippoRAG 2's own pooled numbers to 4 decimals for every graph.
- HippoRAG 2's graph reproduces our earlier HippoRAG 2 reproduction run:
  - Recall@5 is identical on the 578 and on all 1,000 (89.92).
  - Recall@2 differs by 0.1 point on the 578, from ties in passage scores.
- `code/convert_to_openie.py` rebuilds both of our scored HippoRAG inputs byte for byte:
  - the title configuration's: sha256 `951dff55…4950`, 22,220 triples;
  - the earlier configuration's: `f02e7441…5ac3`, 18,735 triples.
- `code/score_recall.py` reproduces the earlier configuration's numbers exactly.

## Published rows, for reference (all 1,000 questions; not comparable with the 578)

The paper's rows are transcribed by hand from the paper; we have not re-checked them against it.

| | Recall@2 | Recall@5 |
|---|---|---|
| HippoRAG 2 paper (arXiv:2502.14802 v2, Table 9) | 76.2 | 90.4 |
| NV-Embed-v2 in the same paper | 67.1 | 76.5 |
| our reproduction of HippoRAG 2 | 75.6 | 89.9 |
| our reproduction, dense | 69.1 | 76.5 |
| HippoRAG 2's graph (this comparison) | 75.5 | 89.9 |
| ours (this comparison) | 72.4 | 86.8 |
| ours, earlier configuration | 71.1 | 85.7 |

## Deviations

1. **The first scored launch stopped with no result.** Both graphs hit the query-stage spend cap during HippoRAG's
   answer-reading step, before writing their retrieval output. The relaunch was retrieval only: HippoRAG's own
   `retrieve()` with no answer reading, the same graphs and caches.
2. **The dense line is the earlier dense run,** not a new one.

## Cost

The cost tables are `tables/t1`–`t9` (CSV); `README.md` describes each one. They are for the earlier configuration's
build and for HippoRAG 2's. Two labels apply:
- **As billed** is what the cloud provider charged for the reservation (4 cores, 16 GiB per container).
- **At cores used** is the same work priced at the cores and memory actually used.

Building the title configuration's graph cost USD 4.25 as billed, on cloud CPUs, with no LLM. Building the LLM graph
held to our schema cost USD 4.12 of LLM calls (`../2wiki-llm-under-schema/`).
