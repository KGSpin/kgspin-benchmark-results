# The plan for this row, as frozen before the run (cleaned copy)

**What this file is:** a cleaned copy of the plan for the LLM-built graph held to our schema. The plan was written and
frozen on **2026-12-05 at 12:52:01 UTC**, before the extraction started, and was not changed afterwards.

**The frozen file's sha256:** `e9f300e2d2ecea44f9c178fa5af37f947c52f9e136dc44d89b53e82cceecccbc`. This copy does not
have that hash. Internal ticket and record names, private script paths, host paths and the names of internal roles
were removed or replaced by a description. Nothing that the plan fixed was changed. Where a value was abbreviated in
the original, it is abbreviated here.

## What changes and what does not

**Only the graph changes.** Every other part of retrieval is the 86.4 row's:
- **The 86.4 row:** the graph from both deterministic pipelines merged, with each title as the subject. Recall@5
  86.38 on the 578.
- **The passages:** the same 6,119, in the same order. Each passage is checked against the sha256 recorded when the
  corpus was first read.
- **The conversion:** the same steps as the 86.4 row.
  1. The engine's outputs go into a run folder of the 86.4 run's shape, with that run's passage list and texts.
  2. The benchmark's input builder, expecting exactly 6,119 passages.
  3. The retrieval harness's own conversion into HippoRAG 2's OpenIE file.

  This path was checked before the run: on the 86.4 row's own outputs it rebuilt that row's OpenIE file byte for
  byte (sha256 `951dff553ddd54bacf2d62294c77f2f5928b888ef15e8c5a09010bc185ed4950`).

**Retrieval configuration (identical to the 86.4 row):**

| item | value |
|---|---|
| harness | the retrieval harness that scored the 86.4 row, at a commit that differs from it only in a spending-cap constant, checked by diff |
| launch | one retrieval-only job on one NVIDIA L40S (Modal), fact filter capped at USD 2.5 |
| HippoRAG | 2.0.0a4, commit `242abfbe`, wheel sha256 `eee80804…`, the `literal_eval` parse patch |
| embedding | `nvidia/NV-Embed-v2` at revision `c50d55f4`, batch 8 |
| settings | `retrieval_top_k` 200, `linking_top_k` 5, `qa_top_k` 5, `max_qa_steps` 3, `graph_type` `facts_and_sim_passage_node_unidirectional`, `corpus_len` 6,119 |
| fact filter (query time) | `meta-llama/llama-3.3-70b-instruct` through OpenRouter, provider pinned to CoreWeave fp16. A fresh run, so no fact-filter cache |
| questions and gold | the harness's pinned question file (sha256 `895cba29…`). It is verified and read only inside the harness's container, as for the 86.4 row. The score reads only the run's retrieved passages and the temporal flag per question |

**Before the launch, with no spend:**
- **cap check:** the harness's spend so far plus USD 2.5 must stay under its cap, and the key's limit must cover the
  fact filter;
- **OpenIE check:** the harness's guard must be on, and the OpenIE file must have 6,119 passages.

## The metric

**Primary:** Recall@5 on the 578 non-temporal questions, the same set as the 76.6, 86.4 and 89.4 rows, reported with
a 95% interval: per-question bootstrap of the mean, 10,000 resamples, seed 20261128, percentile.

**Beside it:** this row minus each of the dense line (76.6), the 86.4 row and HippoRAG 2's own graph (89.4). Each
difference uses the paired per-question bootstrap (same resamples and seed) and gives better / worse / tied counts.

**Secondary:** Recall@2, then all 1,000 questions, each reported after the primary.

**The scoring code** was fixed with this plan.
- It refuses unless the three comparison rows reproduce 76.6, 86.4 and 89.4 to one decimal.
- A self-test with the 86.4 run standing in for this row reproduced the published difference against HippoRAG 2's
  graph: −2.98 (−4.76 to −1.25).

**Context for reading the score:** on a fixed graph, the query side alone moved Recall@5 by at most 0.09 points
across four runs.

**Reported with the score, from the converted graph and the run's record:**
- **edges:** triples in the OpenIE file (edges with both ends admitted);
- **entities:** admitted entities, and graph nodes;
- **passages without a triple;**
- **the share of passages refused:** refused in the first pass; run again in the second pass with no subject; still
  refused after the second pass (these enter the graph empty);
- **cost:** extraction USD, fact-filter USD, cloud GPU time, and the dense-fallback count.

## Run once

- **One extraction, one retrieval run, scored once.** Nothing is fitted, and no setting changes after the score is
  seen. There is no second run.
- **If a stage fails before it writes its results** (infrastructure or a spending cap), the run stops and is reported.
  A relaunch would need a separate decision, would use the same inputs, and the failed attempt would be kept and
  marked.
- **How the result is labelled:** one run of an LLM extraction with nothing fitted on this data. It does not replace the benchmark's primary
  result. The extraction model and the fact filter are the same model family, and the score is read with that in
  mind.
