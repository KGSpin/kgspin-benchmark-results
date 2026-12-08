# Proving run: the public retrieval path on our deterministic graph

**What it is:** one run of this folder's public retrieval and scoring code, on the full 86.4 row, to check that the
public path gives the published figure. The smoke test (`SMOKE.md`) checked only that each step runs, on a small
subset. This run uses the full corpus and all 1,000 questions.

**Written before the launch.** This section was written and staged before the run started. The result is added
below it afterwards, and nothing above the result is changed.

## What runs

**The code:** this repository at `main` (`fba2bff`), from a fresh clone. Nothing in it is changed for this run.
*(Added at publication, outside the pre-launch text: `fba2bff` was a commit in this repository's private history
at the time of the run; the public repository starts from a fresh commit. Since `fba2bff`, the three files below are
unchanged. Elsewhere in `code/`, `make_docs.py` changed one docstring line (the demo folder's name) and
`smoke/smoke.sh` changed its repository pins to the public tags and their comments.)*
- `code/modal_retrieval.py` runs `code/run_retrieval_only.py` on one NVIDIA L40S (Modal).
- `code/score_recall.py` scores the output.

**The graph:** the 86.4 row's OpenIE file, sha256 `951dff553ddd54bacf2d62294c77f2f5928b888ef15e8c5a09010bc185ed4950`.
It is the copy rebuilt from the public release tree and the public blueprint files (`REPRODUCE.md`, "About the
engine"), byte for byte the file the 86.4 row used.

**The data:** HippoRAG 2's 2WikiMultiHopQA questions (1,000) and corpus (6,119 passages), as in `REPRODUCE.md` step 1,
checked by sha256 before use.

**The fact filter:** pinned to the provider and quantisation the 86.4 row used: CoreWeave, fp16, no fallbacks.

## The commands

The NV-Embed-v2 volume was filled for the smoke test with `modal run code/modal_retrieval.py::download`, and is
reused. Then, from `2wiki-a1-vs-a3/`:

    KGSPIN_RESULTS_SECRET=<Modal secret holding the OpenRouter key> KGSPIN_RESULTS_TIMEOUT=1448 \
    modal run code/modal_retrieval.py --questions 2wikimultihopqa.json --corpus 2wikimultihopqa_corpus.json \
        --openie openie_results_ner_meta-llama_llama-3.3-70b-instruct.json --out runs/proving \
        --extra "--provider-order CoreWeave --provider-quantization fp16"

    python3 code/score_recall.py --a runs/proving/query_solutions.jsonl --b <the 86.4 run>/query_solutions.jsonl \
        --pooled-a runs/proving/pooled.json --pooled-b <the 86.4 run>/pooled.json \
        --questions 2wikimultihopqa.json --non-temporal --k 5 --k 2

    python3 code/score_recall.py ... (the same, without --non-temporal: all 1,000 questions)

`--b` is the 86.4 row's own retrieval output. It is not in this repository because it holds passages. Pairing with
it gives, per question, whether the public path retrieved the same passages.

## What we expect

**Recall@5 on the 578 non-temporal questions: 86.4** (the 86.4 row: 86.38).

**The known noise:** on this fixed graph, four retrieval runs moved Recall@5 by at most 0.09 points. That movement
comes from the query-time fact filter, an LLM call. A result inside 86.38 ± 0.09 is a match. Anything outside that
is reported with what differs.

## Run once

- **One launch, scored once.** No setting changes after the score is seen, and there is no second run.
- **A failed stage stops.** That covers infrastructure, a time limit or a spending limit. The run is reported as
  failed and is not relaunched.

**Limits set before the launch:**
- **Cloud GPU: USD 1.00.** It is enforced two ways: the GPU function's own time limit of 1,448 s (USD 1.00 at the
  L40S list rate, with a margin), and a watchdog that stops the app.
- **Fact filter: USD 2.50.** The key's usage is read before and after, and a watchdog stops the run if this run's
  spend passes the limit.
- **Billing** is read before and after.

## How it differs from the 86.4 row's run

**The 86.4 row was scored by our private harness.** That harness makes the same HippoRAG 2 calls with the same
settings. This run uses the public code. Its known differences:

- **Provider pin.** The harness refused any reply served by another provider. The public script asks OpenRouter for
  CoreWeave fp16 with no fallbacks, and does not check which provider served each reply.
  - The public path records no provider per call, so this run cannot count replies from another provider. It relies
    on OpenRouter honouring `allow_fallbacks: false`.
- **Spending and retries.** The harness metered each fact-filter call against a USD cap and kept a per-call ledger.
  The public script does neither; this run caps spend from outside, as above.

## Result

**Run on 2026-12-06, launched once at 04:01 UTC.** It completed with no stage failing and no limit reached.

**Recall@5 on the 578: 86.38, the same as the 86.4 row to the second decimal.**

| | this run | the 86.4 row | difference (paired, 95% interval) | better / worse / tied |
|---|---|---|---|---|
| Recall@5, 578 | 86.38 | 86.38 | 0.00 (0.00 to 0.00) | 0 / 0 / 578 |
| Recall@2, 578 | 74.61 | 74.61 | 0.00 (0.00 to 0.00) | 0 / 0 / 578 |
| Recall@5, 1,000 | 86.78 | 86.78 | 0.00 (0.00 to 0.00) | 0 / 0 / 1,000 |
| Recall@2, 1,000 | 72.42 | 72.38 | +0.05 (0.00 to 0.15) | 1 / 0 / 999 |

**What differs from the 86.4 row's retrieval, question by question** (of 1,000):
- **The top 5:** the passages differ for 2 questions. Neither changes Recall@5.
- **The top 2:** the passages differ for 1 question. It is the one question better at Recall@2 above.
- **The full 200 retrieved:** the order differs for 20 questions, and the set of passages for 3.

These differences are of the size the fact filter's own run-to-run movement gives (above, "The known noise").

**The provider check:** as stated before the launch, this run cannot count replies served by another provider.

**Cost and time:**

| item | value | source |
|---|---|---|
| fact filter, 1,000 questions | USD 2.06 | the key's usage, before and after |
| cloud GPU | USD 0.83 | the Modal account's metered apps and egress, before and after (read at once; it may settle slightly) |
| wall time of `modal run` | 1,158 s | the launch log |
