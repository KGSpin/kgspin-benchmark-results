# The benchmark's design

The design fixes the questions, the metric and the comparison system. The documents themselves are not in this
folder; they carry internal references, so they are summarised here, with the sha256 of each.

| document | sha256 |
|---|---|
| the design of the scored comparison | `79f745862a293c9fb5e23e7b626111f9756ac6f4bfc6d45d3179b9ae93d97fb2` |
| the coverage split (named by sha256 in the design) | `b4ea060c75b5057452ecedf5f1a3a1932bf983d32d3854cdc7297373db57a2f0` |

## What the design sets

- **The questions:**
  - HippoRAG 2's 1,000 2WikiMultihopQA questions and its 6,119 passages, at a pinned dataset revision.
  - The main set is the 578 questions that are not temporal. A question is temporal if any of its evidence relations
    is date of birth, date of death, publication date or inception.
- **The metric:**
  - Recall@5 on the 578; Recall@2 alongside it.
  - Compared per question with a paired bootstrap of the mean difference: 10,000 resamples, seed 20261128, 95%
    percentile interval. No p-value.
- **The comparison system:**
  - HippoRAG 2 retrieving over its own graph, built by its own OpenIE with Llama 3.3 70B Instruct on DeepInfra fp8.
  - Everything after the graph is the same for both graphs: HippoRAG 2.0.0a4 (wheel sha256 `eee80804…`), NV-Embed-v2
    at a pinned revision, and the one parse change to HippoRAG described in `REPRODUCE.md`.
- **Our graph as the design names it:** kgspin-core with the 2Wiki bundle v8b, fitted on the training split (`773125b1…`), two pipelines
  merged, no LLM, at a pinned engine commit, with no subject passed. This is the earlier configuration (85.2 in
  `RESULTS.md`). The 86.4 row uses bundle v8b-sr, with each passage's title as its subject and 12 self-reference
  words, as `RESULTS.md` describes.
- **The design's rules:**
  - Two builds of our graph had to be identical before any result was read.
  - One scored run per graph, and no graph re-run because of its score.
  - A spend ceiling per stage.
  - Results reported in full whichever graph leads.
- **The coverage split:**
  - The threshold: a predicate counts as covered when it has at least 10 facts in the data the bundle was fitted on, and the bundle recovers at
    least 0.30 of them.
  - The classes file and the bucket rule.

The design also defines extraction metrics (recall against 2Wiki's evidence triples, an audited precision and F1,
failure categories). They are not reported in this folder.
