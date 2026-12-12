# Long documents (10-K): the sample answer key

Facts found under the right relation, out of the 496 in the sample answer key in kgspin-examples
(<https://github.com/kgspin/kgspin-examples>, `extract-demo/answer-keys/`), across eight public 10-K filings. Each LLM
count comes from **one run** and varies from run to run.

| Pipeline | Llama 3.3 70B (DeepInfra, fp8), one run | Llama 3.1 8B (DeepInfra, fp8), one run |
|---|---|---|
| KGSpin deterministic (no LLM) | 207 | 207 (no LLM) |
| KGSpin agentic | 166 | 31 |
| HippoRAG 2, its predicates mapped onto the six relations (85 phrases) | 186 | 123 |

The counts for each filing, and the commands to repeat the 8B runs, are in kgspin-examples:
`extract-demo/docs/ten-k-llm-runs.md`, section "Our runs".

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
  3.2 GB of models on the first run. Two runs give the same graph.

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
