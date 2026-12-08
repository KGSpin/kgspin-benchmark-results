# Methodology: the LLM-built graph held to our schema

The run's figures below come from its own records (`graph/run-header.json`) and its score file. The
data, the retrieval pipeline, the metric and the statistics are those of `../2wiki-a1-vs-a3/METHODOLOGY.md`, which
this document does not repeat. It covers only what is different: how the graph was built.

## 1. What this row is

**Built by an LLM:** for each passage, an LLM proposes entities and relations.

**Held to our schema:** kgspin-core admits only entities of the bundle's types and relations of its predicates, and
it records where in the text each one came from.

**What the graph shares with our deterministic graph (the 86.4 row):**
- the bundle, and so the same types and relations;
- the same 6,119 passages;
- the same subject for each passage;
- the same conversion into HippoRAG 2's input;
- the same retrieval.

**What differs:** the extraction. One LLM flow (`agentic_flash`) replaces the two deterministic pipelines.

| | this row | our deterministic graph (86.4) |
|---|---|---|
| engine | kgspin-core `f11eec0b`, its public export tree (engine code identical to `9f2eea94`; the release `v0.3.0` adds a fix on this row's path, see below) | kgspin-core `c6f8c7cc` |
| flow | `agentic_flash` 6.3.2, one flow | `discovery_deep` and `fan_out_deep`, merged |
| LLM in the build | yes (below) | no |
| bundle | v8b-sr, sha256 `eec4d2becbb6837a97096ae062df1a12180dd68712884c76efcec028abe78fe5` | the same |
| genre | `news_article` (sha256 `afc228bb…`, the file the run used; the public file is `061eb055…`, differing only in comments and its free-text note) | the same |
| subject per passage | the 86.4 row's, unchanged | — |
| retrieval and scoring | identical | — |

**The engine commit:** the run used the public export tree of kgspin-core `f11eec0b`, the export tree of that
time; its runner has sha256 `09310607…a0b4` (`graph/run-header.json`). Its engine code is byte for byte that of
`9f2eea94`: the commits between them change only `examples/`, `docs/release/PATHS-public.txt`,
`KNOWN_LIMITATIONS.md`, `NOTICE`, and the copyright holder's name in `LICENSE`, `README.md` and `pyproject.toml`. No
result or hash in this folder depends on which of the two is checked out.

**The public release is kgspin-core `v0.3.0`,** which adds one engine fix on this row's path: a filer's defined short
name is bound to the filer, and web and e-mail addresses are left out of a lower-case count. **This row has not been
shown to reproduce under `v0.3.0`.** From this run's own records: none of its 128 structural-token refusals has a
lower-case count that changes when addresses are left out; the short-name step would bind one candidate in the 6,119
passages ("Julius Caesar", the name Drusus Julius Caesar assumed, in that passage), a candidate that carried no edge
and was refused for lack of relationship support.

**Where the files come from:**
- **The flow file:** `agentic_flash.FLOW-v6.3.yaml`, sha256
  `8eee8d0e3dbb726e9318e36f901c7fe0b1a07a1e4ac35c2e377de701b3422744`, the file our run used. The public file
  (kgspin-blueprint `v0.1.0`, `references/flows/`)
  is `d6eff0b69514423a33e2963c0b1234eb0a80924f7e501ab51477809d01399d46`, generated from it with shorter comments;
  parsed, it is equal to it key for key.
- **The bundle:** the one benchmarked for the 86.4 row. The published recompile is `twowiki-sr.v6.3.48.compiled.json`
  (`8bc156ab…`), see `../2wiki-a1-vs-a3/REPRODUCE.md`.

## 2. The LLM

| item | value |
|---|---|
| model | `meta-llama/llama-3.3-70b-instruct` |
| route | OpenRouter, provider pinned to DeepInfra (`deepinfra/turbo`), no fallbacks. A reply from any other provider is refused. |
| reasoning | off |
| prompt examples | none: the bundle declares none |
| seed | none: the provider exposes none |
| calls | 6,446: 6,309 in the first pass (6,119 passages) and 137 in the second (135 passages); all served by DeepInfra |

The same model family builds HippoRAG 2's own graph (on DeepInfra fp8) and runs the query-time fact filter (on
CoreWeave fp16). Section 6 says what that means for reading the result.

## 3. The process

1. **Passages and subjects.** These are the 86.4 row's, passage for passage. Each passage's text is checked against
   the chunk it came from:
   - 4,700 passages run with their title as subject, 1,805 of them with a surname alias;
   - 1,419 run with no subject, because their text does not write the title.
2. **First pass.** Every passage runs through `agentic_flash` once.
   - **The engine admits** only entities of the bundle's types and relations of its predicates.
   - **It checks each relation's evidence:** the model's quoted sentence must be found in the passage, and both ends
     must appear in it. That check is recorded per edge.
   - **Edges that fail the check are kept,** and the count of checked and unchecked edges is reported.
3. **Second pass.** A passage refused because its subject could not be placed in the graph is run again with no
   subject. This is the same fallback as the 86.4 row's.
4. **Lost replies.** kgspin-core's parser reads a reply it cannot parse as nothing, so that passage keeps an output
   with no relations from that call. Such replies are counted and not retried.
   - **The run stops** if unreadable replies pass 5% of all replies.
   - **In the run,** 111 of 6,446 replies (1.7%) were unreadable.
5. **Assembly.** Each passage's chosen output (first pass, or the second pass where it ran) goes into the same
   conversion as the 86.4 row: core's output, then HippoRAG 2's OpenIE file.
   - **The path was checked before the run:** fed the 86.4 row's own outputs, it rebuilt that row's OpenIE file byte
     for byte (sha256 `951dff55…4950`).
   - A passage still refused after the second pass enters the graph empty.
6. **Retrieval and scoring,** exactly as for the 86.4 row: same HippoRAG 2 version, embedding model, settings and
   fact filter (`../2wiki-a1-vs-a3/METHODOLOGY.md`, section 4).

**Spend limits set before the run:**
- USD 8.00 for the extraction and the fact filter together, on one key;
- USD 1.00 of cloud GPU for the retrieval step, enforced by stopping the job.

## 4. What was fixed before the run

**The plan was written and frozen** on 2026-12-05 at 12:52 UTC, before the extraction started. Its sha256 is
`e9f300e2d2ecea44f9c178fa5af37f947c52f9e136dc44d89b53e82cceecccbc`. It fixed:
- **the retrieval configuration:** identical to the 86.4 row's except the graph;
- **the metric:** Recall@5 on the 578, with a per-question bootstrap interval (10,000 resamples, seed 20261128), and
  the paired differences against the dense, 86.4 and 89.4 rows;
- **the scoring code:** it refuses to score unless the three comparison rows reproduce 76.6, 86.4 and 89.4;
- **one run.** Nothing fitted on this data, no second run, and no change after the score is seen. A failed stage stops and is
  reported, not relaunched.

A cleaned copy of the plan is `PLAN.md`: internal names and paths removed, nothing it fixed changed. It
therefore does not carry the sha256 above, which is the frozen file's.

## 5. Not repeatable by construction

The LLM samples its replies at the provider, and no seed is exposed. A second run of this extraction would give a
different graph. For contrast, our deterministic graph is identical build to build, and HippoRAG 2's own LLM graph
shared about 55% of its triples across two builds (`../2wiki-a1-vs-a3/RESULTS.md`, Variance).

That is why this row is run once and reported as one run. Its interval covers which questions were asked, not how
much a rebuild of the graph would move the score. A rebuild's effect is not measured here.

## 6. In-sample, and limits

- **The bundle (v8b-sr)** was chosen after this evaluation set's earlier scores and a reading of its questions
  (`../2wiki-a1-vs-a3/METHODOLOGY.md`, section 7).
  - This row inherits that.
  - The LLM, the flow and the extraction settings were not fitted on this evaluation set.
- **One model family throughout.** The LLM that builds this graph is the same model family that runs the fact filter
  and builds HippoRAG 2's graph. A different extraction model could score differently.
- **Unchecked edges are kept** (section 3): 4,201 of the 18,300 edges (23.0%) failed the evidence check. Each
  edge's result is in the published graph (`evidence_check`).
- **Retrieval only.** No answers were generated, as for every row in `../2wiki-a1-vs-a3/`.
- **Not shown:** the variance of this graph across rebuilds (section 5), or how it compares on other datasets.

## 7. Cost and time

| item | value | source |
|---|---|---|
| LLM calls in the build | 6,446 | `graph/run-header.json` |
| USD of the build (LLM) | 4.12 | `graph/run-header.json`, from the provider's per-call cost |
| build wall time and process count | 8.7 h from the first call to the last; 8 to 16 processes, narrowed when the provider rate-limited | `graph/run-header.json` |
| index and retrieval wall time on one L40S | 1,351 s | the run's log |
| cloud GPU USD | 0.85 | the Modal account's billed total, before and after |
| fact filter USD, 1,000 questions | 2.07 | the retrieval run's per-call ledger |

## 8. Reproducing

The steps are those of `../2wiki-a1-vs-a3/REPRODUCE.md`, with step 2 replaced by `code/run_llm_under_schema.py`:
- it runs the passages in parallel through kgspin-core's public runner;
- it does the no-subject second pass for refused passages;
- it resumes where it stopped;
- it reads the key from the environment only.

Install kgspin-core with `uv sync --extra openai`. Its `final/` folder is the converter's single `--flow` input.

**Tested so far:** on 10 passages in the smoke test (`../2wiki-a1-vs-a3/SMOKE.md`), not at full scale. Our own run used a private
driver with the same steps plus spend and rate guards. Engine: kgspin-core `v0.3.0`.
The smoke test ran on `f11eec0b`, and this row has not been shown to reproduce under `v0.3.0` (above).

## 9. Licences

- **This folder redistributes no question, passage, answer, prompt or LLM reply.** It does publish the graph
  (`graph/graph.tar.gz`): entity names, types and relations, with no passage text.
- **Used, not redistributed:**

  | item | licence |
  |---|---|
  | HippoRAG | MIT |
  | 2WikiMultiHopQA | Apache-2.0 |
  | its passages | CC BY-SA |
  | NV-Embed-v2 | CC BY-NC 4.0 |
  | Llama 3.3 | Llama 3.3 Community Licence |

- **The graph** (`graph/graph.tar.gz`) is published under CC BY-SA 4.0. Its entity names and relations are taken
  from the 2WikiMultiHopQA corpus passages, which come from Wikipedia. Credit: Wikipedia contributors, and
  2WikiMultiHopQA (Ho et al., 2020). The full notice is `graph/LICENSE-graph.md`.
- **Built with Llama.** The graph was extracted with Llama 3.3 (`meta-llama/llama-3.3-70b-instruct`). Llama 3.3 is
  licensed under the Llama 3.3 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.
