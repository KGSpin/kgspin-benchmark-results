# Methodology: 2WikiMultiHopQA retrieval, our graph against HippoRAG 2's own graph

This document lets an outside reader check how every row in `RESULTS.md` was produced. It says what was measured,
how, with what, in what order, and what the result does not show. Every figure here comes from a file in this
folder; the file is named beside it. The steps to rerun each row are in `REPRODUCE.md` and are not repeated here.

## 1. Credits

- **HippoRAG 2** does all the retrieval: <https://github.com/OSU-NLP-Group/HippoRAG>. Papers:
  - Gutiérrez et al., *From RAG to Memory: Non-Parametric Continual Learning for Large Language Models*,
    arXiv:2502.14802 (HippoRAG 2);
  - Gutiérrez et al., *HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models*,
    arXiv:2405.14831.
- **The questions and passages** come from 2WikiMultiHopQA: Ho et al., *Constructing A Multi-hop QA Dataset for
  Comprehensive Evaluation of Reasoning Steps*, COLING 2020 (<https://aclanthology.org/2020.coling-main.580>), in the
  1,000-question sample HippoRAG 2's authors released.
- **The embedding model** is NVIDIA's NV-Embed-v2. **The LLM** is Meta's Llama 3.3 70B Instruct, served through
  OpenRouter.

## 2. The data

| item | what it is | source |
|---|---|---|
| questions | 1,000 2WikiMultiHopQA questions, as released by HippoRAG 2's authors | Hugging Face `osunlp/HippoRAG_2`, file `2wikimultihopqa.json`, revision in `REPRODUCE.md` |
| corpus | the 6,119 passages released with those questions: the questions' supporting and distractor passages | same dataset, `2wikimultihopqa_corpus.json` |
| gold passages per question | HippoRAG 2's own rule (`get_gold_docs`): the passages whose titles are the question's supporting facts | HippoRAG 2.0.0a4 |
| data our bundle was fitted on | the official 2WikiMultiHopQA **training** split (`train.json` from the authors' April 2021 release) | section 9 |

**Which questions are scored.**
- **The main set** is the 578 non-temporal questions.
- **Temporal questions:** a question is temporal if any of its evidence triples has the relation date of birth, date
  of death, publication date or inception. That gives 422 of the 1,000.
- **When this was fixed:** on 2026-11-22, before any run (section 7).
- **Reported too:** scores on the 422 and on all 1,000 (`RESULTS.md`). Our schema has no date relations
  (`RESULTS.md`, "Where the earlier configuration lost passages"), so the main set measures the questions both graphs
  can express.

**Nothing was sampled by us.** The 1,000 questions and 6,119 passages are used as released, and every passage is
indexed for every row.

## 3. The rows

**Everything after the graph is identical in every row:** the same HippoRAG 2 code, embedding model, fact-filter LLM
and settings (section 4). Only the graph HippoRAG retrieves over changes.

| row | the graph | how it was built | LLM in the build |
|---|---|---|---|
| dense | none | NV-Embed-v2 passage retrieval alone; a reference line | no |
| HippoRAG 2's graph | HippoRAG 2's own OpenIE triples | HippoRAG 2's OpenIE prompts, Llama 3.3 70B Instruct on DeepInfra fp8 | yes |
| ours, earlier configuration (85.2) | kgspin-core's triples | bundle v8b, two pipelines (`discovery_deep`, `fan_out_deep`) merged per passage, no subject passed | no |
| **ours (86.4, the headline)** | kgspin-core's triples | bundle v8b-sr, the same two pipelines, each passage's title as its subject, plus 12 self-reference words | no |

**Ours against HippoRAG 2's graph:** only the triples and entities in HippoRAG's OpenIE input differ. Our triples
enter through `code/convert_to_openie.py`, which writes HippoRAG's own OpenIE file format. HippoRAG then indexes that
file exactly as it indexes its own OpenIE output.

**The 86.4 row against the 85.2 row:** one switch, the subject (`RESULTS.md`, "What the title configuration
changes"):
- the bundle adds 12 self-reference words;
- each passage's title is passed as its subject;
- there are two fallbacks: a passage whose text does not write its title runs without a subject, and a passage the
  engine refuses runs again without one.

## 4. The retrieval pipeline, step by step

All rows ran on the same harness code. The harness commits differed only in a spend-cap constant.

| step | what happens | pinned value |
|---|---|---|
| 1. passages | each passage becomes the chunk `f"{title}\n{text}"` | 6,119 chunks |
| 2. graph input | HippoRAG reads an OpenIE file: entities and triples per chunk. For HippoRAG 2's row it is HippoRAG's own OpenIE output; for ours it is the converted file. Dense uses none. | ours: sha256 `951dff55…4950` (86.4), `f02e7441…5ac3` (85.2) (`REPRODUCE.md`) |
| 3. index | NV-Embed-v2 embeds the chunks, the entities and the triples (as text). HippoRAG builds its graph: entity and passage nodes, triple edges, passage–entity edges, and synonymy edges between similar entities. | HippoRAG 2.0.0a4, wheel sha256 `eee80804…`, upstream commit `242abfbe`; NV-Embed-v2 revision `c50d55f4`; batch 8; `graph_type` `facts_and_sim_passage_node_unidirectional` |
| 4. fact retrieval | each question is embedded, and the most similar triples are taken | `linking_top_k` 5 |
| 5. fact filter | an LLM call per question keeps the triples relevant to it (section 5) | Llama 3.3 70B Instruct |
| 6. ranking | with kept triples: personalized PageRank over the graph, seeded from them and from dense passage scores. With none kept: HippoRAG falls back to dense passage retrieval. | `retrieval_top_k` 200 |
| 7. output | the ranked passages per question (`query_solutions.jsonl`) and HippoRAG's own pooled recall | — |

**Not run:** HippoRAG's answer reading. That makes `qa_top_k` 5 and `max_qa_steps` 3 inert, and no EM/F1 is
reported.

**Hardware:** one NVIDIA L40S (46 GB) for indexing and retrieval (`tables/t10-retrieval-runs.csv`).

**One change to HippoRAG:** its OpenIE triple parser's `eval()` became `ast.literal_eval`. This touches HippoRAG 2's
own OpenIE build only (`REPRODUCE.md`).

## 5. The LLM fact filter

| item | value |
|---|---|
| what it does | HippoRAG 2's query-time filter: an LLM reads the candidate triples and returns those relevant to the question |
| prompt | HippoRAG 2's shipped filter prompt (no prompt file passed, so HippoRAG uses its built-in one) |
| model | `meta-llama/llama-3.3-70b-instruct` through OpenRouter |
| provider | pinned to CoreWeave fp16, no fallbacks. A response from any other provider is refused. |
| sampling | HippoRAG's defaults. The provider exposes no seed. |
| calls | 1,000 per run, one per question (`tables/t10-retrieval-runs.csv`) |
| cost | about USD 2.06 per run of 1,000 questions (`tables/t10-retrieval-runs.csv`) |

**The filter is not byte-repeatable.** Section 8 measures how much that moves the score.

**When the filter keeps no triple,** HippoRAG falls back to dense retrieval. How often that happened is a property of
each graph, reported per row in `RESULTS.md`:
- ours: 423 of 1,000;
- HippoRAG 2's graph: 217.

## 6. The metric and the statistics

**Recall@k** for one question is the share of its gold passages found in the top k retrieved passages. A row's
Recall@k is the mean over questions, times 100. This is HippoRAG 2's own definition. Our computation matches
HippoRAG's pooled numbers to 4 decimals for every row (`RESULTS.md`, Checks).

**The main measure** is Recall@5 on the 578. Recall@2 is reported beside it.

**Interval for one row:** a per-question bootstrap of the mean:
- 10,000 resamples of the questions with replacement;
- seed 20261128;
- the 2.5th and 97.5th percentiles of the resampled means.

| row | Recall@5 on the 578 (95% interval) |
|---|---|
| dense | 76.56 (74.52 to 78.55) |
| ours, earlier configuration | 85.16 (83.35 to 86.94) |
| **ours** | **86.38 (84.60 to 88.15)** |
| HippoRAG 2's graph | 89.36 (87.67 to 90.96) |

Source: `tables/t12-recall-intervals.csv`, which also covers all 1,000 questions and Recall@2.

**Comparing two rows:** a paired per-question bootstrap of the mean difference:
- the same questions in both rows;
- the same 10,000 resamples and seed;
- a percentile interval;
- the counts of questions where one row is better, worse or tied.

The paired interval is the one to read for a comparison. It is narrower than the single-row intervals because both
rows see the same questions. No p-values are reported. Values: `RESULTS.md`, "Paired comparison". Code:
`code/score_recall.py`.

## 7. What was fixed before each run, and when

The full table is `tables/t11-what-was-fixed-when.csv`. In short:

| when (UTC) | fixed or done |
|---|---|
| 2026-11-22 | The temporal rule, and so the main set of 578, fixed before any run. |
| 2026-11-23 | HippoRAG 2 reproduced: its own graph and the dense run. Their aggregate scores became known to us. |
| before 2026-12-01 | Our bundle was fitted on the 2WikiMultiHopQA training split only (section 9). |
| 2026-12-01 | **Design signed.** Until then our side had seen only the aggregate scores of the 2026-11-23 runs, and no per-question result. It fixed the questions (the 578), the metric, the bootstrap and seed, the comparison system, the bundle (v8b, sha256 `773125b1…`), one scored run per graph, and two identical builds of our graph before any result was read. Document hashes are in `design/README.md`. |
| 2026-12-01 | Our earlier configuration built twice; the builds were identical (`determinism/a1-graph-hashes.json`). |
| 2026-12-02 | **Scored:** the earlier configuration (85.2) and HippoRAG 2's graph (89.4). |
| 2026-12-02 | After scoring, the evaluation questions, their evidence and their gold passages were read line by line. This produced the gap analysis in `RESULTS.md` (table `t7`). |
| 2026-12-02 | **The title configuration (86.4) was chosen after that read and after the 85.2 score.** It was built once and scored once. |
| 2026-12-02 to 2026-12-03 | Variance work (section 8). No scored row changed. |

**What this means for the 86.4 row.** The design fixed the 85.2 row's configuration before any evaluation question
was read. The 86.4 configuration was chosen with knowledge of this evaluation set: the 85.2 score, and a reading of
where it lost passages. It is the headline because it is the configuration we ship, and it was run once and not
adjusted after its score. But it is not a blind test. Its 1.2-point gain over the 85.2 row (interval 0.30 to 2.16)
should be read as measured on the questions that motivated it. A clean estimate would need fresh questions.

## 8. Variance

**The query side, on a fixed graph.**
- **Method:** the OpenIE input was held byte-identical, and indexing, retrieval and the fact filter were run three
  more times per graph. Each rerun started with no filter cache, so every filter call was made fresh.
- **Result:**
  - Recall@5 on the 578 moved by at most 0.09 points for our graph and 0.00 for HippoRAG 2's.
  - Top-5 lists were identical in all four runs for 991 and 992 of 1,000 questions.
- **Sources:** `RESULTS.md` (Variance) and `tables/t10-retrieval-runs.csv`.

**HippoRAG 2's graph, built twice.**
- **Method:** a second full OpenIE build with the same model, provider, prompts and settings, scored once.
- **Recall@5:** it moved by +0.13 on the 578 (interval −0.78 to 1.04).
- **The graphs themselves differ:** the two builds share about 55% of their distinct triples (Jaccard 0.549).
- **Sources:** `RESULTS.md` and `tables/t4-reproducibility.csv`.

**Our graph, built twice.**
- **Earlier configuration:** two independent builds and a third on the release engine commit gave the same graph
  hash. Entity and edge Jaccard was 1.0 (`determinism/a1-graph-hashes.json`).
- **Title configuration:** its OpenIE input is rebuilt byte for byte from the saved engine outputs. A second full
  build of it on the 6,119 passages was **not** run.

## 9. In-sample and out-of-sample

| item | in-sample to this evaluation? |
|---|---|
| HippoRAG 2, NV-Embed-v2, Llama 3.3 | no: used as released |
| our engine | no: it carries no dataset content. Everything specific to 2WikiMultiHopQA is in the bundle. |
| our bundle v8b (85.2 row) | **fitted on 2WikiMultiHopQA's training split only.** The examples it was fitted on were chosen to avoid passages whose titles appear in the evaluation corpus. The evaluation question ids were used only to exclude them. No evaluation question, passage, answer or per-question result reached the fitting. The aggregate dense and HippoRAG 2 scores on all 1,000 were known to the people directing the fitting. |
| our bundle v8b-sr and the title setting (86.4 row) | **chosen after this evaluation set's 85.2 score and a reading of its questions and evidence** (section 7) |
| the coverage split in `RESULTS.md` | built from the bundle's recall on its own training data, fixed in the design |
| the gap analysis (`t7`) | computed from the evaluation questions' evidence, after scoring; descriptive only |

## 10. Known limitations, and what the result does not show

- **Retrieval only.** No answers were generated, so nothing here says how answer accuracy compares.
- **One dataset, one corpus size.** 2WikiMultiHopQA is built from Wikipedia with templated relations, which suits a
  fixed schema. Other datasets may differ.
- **The 86.4 row is not a blind test** (section 7).
- **Our schema has no date relations,** hence the main set of 578. On all 1,000 the gap to HippoRAG 2's graph is
  similar (`RESULTS.md`).
- **The surname alias** in the 86.4 build used an internal person typing that is not published. A rebuild can differ
  on a few passages (`REPRODUCE.md`, "Known difference").
- **The 85.2 row has not been re-run from the public files.** Its bundle is published (kgspin-blueprint
  `examples/twowiki.v6.3.48.compiled.json`, sha256 `773125b1…`); `REPRODUCE.md` step 2 gives the settings.
- **The dense line is the 2026-11-23 run,** not a new one.
- **The scored relaunch of the 85.2 and 89.4 rows reused the first launch's caches.** That first launch stopped at its
  spend cap during answer reading (`RESULTS.md`, Deviations).
- **Provider pinning:** plain HippoRAG uses OpenRouter's default routing; our runs pinned the providers
  (`REPRODUCE.md`). The fact filter's answers can differ by provider.
- **Dense fallback is common for our graph** (423 of 1,000 questions). Part of our score is therefore dense
  retrieval's.
- **Not shown:**
  - that our graph is better or worse for other uses;
  - cost or speed at other scales beyond the linear projection in `tables/t5-scaling.csv`;
  - anything about the second-build variance of our 86.4 graph, which was not run.

## 11. Cost and time per row

All costs are in USD, at list prices.

| row | build the graph | build time | index (GPU) | fact filter per 1,000 questions | sources |
|---|---|---|---|---|---|
| dense | none | none | 235 s | none | `tables/t2`, `t3` |
| HippoRAG 2's graph | 1.285 of LLM calls | 21,684 s with no rate limit; 47,160 s as run | 952 s | 2.066 | `tables/t2`, `t3`, `t8` |
| ours, earlier configuration | 4.085 of cloud CPU as billed (1.338 at cores used) | 2,545 s side by side; 3,945 s as run | 462 s | 2.056 | `tables/t1`, `t2`, `t3`, `t8` |
| **ours** | 4.25 of cloud CPU as billed, no LLM | | 500 s (embedding 485 s and synonymy 15 s) | 2.058 | `RESULTS.md` (Cost), `tables/t10` |

The full stage-by-stage wall times per run are in `tables/t10-retrieval-runs.csv`. Costs left out of the tables, such
as the one-time cost of fitting our bundle, are listed with the reason in `tables/t6-not-in-table.csv`.

## 12. Reproducing

`REPRODUCE.md` gives the steps for every row from public software and data. The 85.2 row is the one we have not re-run
from the public files; its bundle is published. The scoring code is in `code/`.

## 13. Licences

**What this folder redistributes:** only our own work, namely documentation, result tables, hashes and code. It holds
no question, passage, gold passage, answer, prompt or LLM output.

**What was used but is not redistributed:**

| item | licence |
|---|---|
| HippoRAG | MIT |
| 2WikiMultiHopQA | Apache-2.0 |
| its passages (Wikipedia text) | CC BY-SA |
| NV-Embed-v2 | CC BY-NC 4.0 |
| Llama 3.3 | Llama 3.3 Community Licence |
