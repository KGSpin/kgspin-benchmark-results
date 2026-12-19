# kgspin-benchmark-results

Results of the KGSpin benchmarks: the method, the numbers and how to read them, the scripts to rebuild them, and one
published graph. The bundles the runs used are in the `examples/` folder of kgspin-blueprint at tag `v0.1.0`
(<https://github.com/kgspin/kgspin-blueprint/tree/v0.1.0/examples>); its `main` holds later recompiles, not these
files. The earlier configuration's bundle is there exactly as it ran. The bundle the other rows used is there as a
recompile (`2wiki-a1-vs-a3/REPRODUCE.md`). Nothing in this repository is needed to build or fit a bundle.

## What is in this repository

- `2wiki-a1-vs-a3/`: KGSpin deterministic's graph against HippoRAG 2's own LLM-built graph, on 2WikiMultihopQA
  retrieval. The headline result. The folder is named after the benchmark's row labels: A1 is our graph, A3 is
  HippoRAG 2's own graph.
- `2wiki-llm-under-schema/`: the same test with KGSpin agentic's graph (an LLM held to the same schema), run once;
  includes the published graph.
- `10k-sample-key/`: KGSpin deterministic, KGSpin agentic and HippoRAG 2 on eight public 10-K filings, scored against
  the sample answer key in kgspin-examples; the LLM rows with two models, one run each.

**Where to start:** a folder's `RESULTS.md` (in `2wiki-llm-under-schema/`, its `README.md`), then `METHODOLOGY.md`.
`10k-sample-key/` has only a `README.md`, which holds its results and method.

**The file names:**
- `README.md`: the folder's summary, its headline numbers and what each file holds.
- `RESULTS.md`: the numbers with their intervals, and how to read them.
- `METHODOLOGY.md`: how each row was produced, for an outside reader to audit.
- `REPRODUCE.md`: the steps to rebuild each row from public software and data.
- `PROVING-RUN.md`: one run of the public retrieval and scoring code on the full headline row, which gave the
  published figure.
- `SMOKE.md`: every step of `REPRODUCE.md` on a small subset, to check that the steps run; its score is not a result.
- `PLAN.md`: the plan for the LLM row, fixed before its run. The published copy has internal names and paths
  removed; nothing it fixed is changed.
- `design/`: the benchmark's design (the questions, the metric, the comparison system), with each document's sha256.
- `tables/`: the CSV tables behind the cost, reproducibility and gap numbers.
- `determinism/`: graph hashes from repeated builds of our deterministic graph (its earlier configuration).
- `code/`: the scripts that convert a graph, run retrieval and score it, and the smoke test; in
  `2wiki-llm-under-schema/`, the LLM row's runner.

**Long documents:** `10k-sample-key/` gives the long-document (10-K) results on the sample answer key in
kgspin-examples (eight public filings, 496 facts). The talk's results on its own, larger key are not published here.

**Licences:** code and text are Apache-2.0 (`LICENSE`; Copyright 2026 Pireno, LLC; credits in `NOTICE`). The
published graph in `2wiki-llm-under-schema/graph/` is CC BY-SA 4.0 (its `LICENSE-graph.md`). Security: `SECURITY.md`.

This project is built with AI-assisted development, using an
[agentic workflow template](https://github.com/apireno/agent-workflow-template).
