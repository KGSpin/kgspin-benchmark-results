# Smoke test of REPRODUCE.md (2026-12-05)

**What it is:** every step of `REPRODUCE.md`, followed as written, on a small subset, from fresh checkouts and clean
environments.

**What it checks:** that each step runs and that a score comes out. **The score is not a result.** It is not reported
here and was not used for any decision.

**What is not covered:** the full 86.4 row. That was run separately, after this smoke test: the public retrieval
script on the full corpus and all 1,000 questions gave the 86.4 row's figure, Recall@5 86.38 on the 578
(`PROVING-RUN.md`; `REPRODUCE.md`, "What has and has not been run").

## The subset

| item | value |
|---|---|
| questions | 20 of the 422 temporal questions, none of the 578 in the main set; `code/smoke/select_subset.py`, seed 20261205 |
| passages | the questions' supporting passages, 60 in all, already above the target of 50 |
| our copy of the data | the same files, by sha256, as the Hugging Face revision in step 1; we drew the subset from our own copy |

## Outcome, step by step

| step | ran? | notes |
|---|---|---|
| 1. data | yes, from our copy | the selection rule reproduces the 422 temporal questions |
| 2. engine install (fresh clones, `uv sync`) | yes, after findings 1–4 | Python 3.12 from uv |
| 2. `docs.json` (`code/make_docs.py`) | yes | 49 passages with a subject, 11 without, no alias (no person list published) |
| 2. both pipelines, then the no-subject fallback | yes | 3 and 2 passages refused, then re-run with no subject; none still refused |
| 2. again with the published flow copies | yes | the converted input is byte for byte the same as with the flows we ran: sha256 `9512219a…`, 264 triples |
| 3. convert | yes, after finding 7 | 60 passages, 264 triples |
| 4. retrieval, our graph (Modal, one L40S) | yes, after findings 8–10 | 20 of 20 questions answered; no LLM error in the log |
| 4. retrieval, HippoRAG 2's own graph | yes | 20 of 20 questions |
| 5. score | yes | a score was produced; the check against HippoRAG's own pooled numbers passed |
| LLM row's runner, 10 passages (`../2wiki-llm-under-schema/code/`) | yes, after finding 12 | 10 of 10 passages, rc 0; a rerun resumed with nothing to do; 26 triples after conversion; the second pass was not needed, so it was not exercised |

**Cost:**
- Modal: USD 0.13 for the image build, the model download and three short GPU runs.
- LLM calls: about USD 0.10, estimated from the call counts (40 fact-filter calls, OpenIE of 60 passages, and 10
  extraction calls). The key's spend was shared with another run at the time, so it cannot be read separately.

## Findings, and what was changed

Each failure, or each step `REPRODUCE.md` did not cover, was fixed in the document or the code, and that step was
run again.

**Engine install**

1. **The sibling packages were not pinned.** kgspin-core installs kgspin-errors and kgspin-interface from checkouts
   next to it. Step 2 now names their commits; the public tags are still to be filled in.
2. **The Python versions were wrong.** kgspin-core needs Python 3.11+, while HippoRAG 2.0.0a4 runs on 3.10, so two
   environments are needed. The "You need" list said 3.10+; it now lists both.
3. **The install command was missing.** Step 2 now says to run `uv sync` in kgspin-core, after cloning the four
   repositories side by side.
4. **The LLM row needs an extra.** It needs `uv sync --extra openai`. Without it, kgspin-core runs the LLM flow with
   no LLM: it returns rc 0 and empty outputs, and only a `[DEGRADED]` log line says so. The runner now refuses to
   start without the extra, and fails any batch that ran without it. Step 2 says so.

**Building the graph**

5. **The passage file was described wrongly.** Step 2 said to write `title + "\n" + text` into each passage's file.
   Our runs wrote the `text` only and passed the title as the subject, so following the document would have given a
   different graph. Step 2 is corrected, and the new `code/make_docs.py` builds `docs.json` and the passage files. The
   document had given no code for this step before.
6. **The two pipelines need separate output folders.** One `docs.json` for both would write the same files twice.
   Step 2 now says so, gives the full command, and notes that the runner exits with code 4 when a passage is refused,
   which is expected.
7. **The converter could not read the engine's own layout.** The engine writes `<doc>/<doc>-output.json`; the
   converter looked only for `<doc>-output.json`. It now reads both. For flat input its output is unchanged, so the
   byte-for-byte checks in `RESULTS.md` still hold.

**Retrieval**

8. **`pip install hipporag==2.0.0a4` fails.** The wheel declares `openai==1.91.1`, which was never published. Step 4
   now installs from a published, hash-locked requirements file (`code/requirements-hipporag-gpu.lock.txt`, the
   environment our runs used), then the wheel by hash with `--no-deps`.
9. **The model did not load offline.** HippoRAG 2 loads NV-Embed-v2 by name, so with the hub offline the pinned
   revision has to be the cache's `main`. `code/modal_retrieval.py` now sets it, as our harness did.
10. **The Modal secret is needed for every Modal step.** That includes the model download. The wrapper's header
    says so.

**Scoring**

11. **`score_recall.py` crashed on an empty question set.** With `--non-temporal` on a subset of temporal questions
    it divided by zero. It now refuses with a message, and step 5 says to leave the flag out on such a subset.

**Our own code**

12. **The LLM-row runner had a bug.** It resolved the virtual environment's Python to the base interpreter, which
    lost the installed packages. Fixed, then re-run.

**At publication**

13. **The smoke test ran on private commits.** The commits pinned in step 2 then (for example kgspin-core `acf9c255`)
    are from our private history. The public repositories were published as fresh commits, so step 2 and
    `code/smoke/smoke.sh` now name the public tags (kgspin-core `v0.3.0`, kgspin-errors `v0.1.0`, kgspin-interface
    `v0.59.0`). The smoke test has not been re-run on the tags.
14. **The private kgspin-core repository is 5.8 GB,** almost all of it documentation. The published one is not. This
    affects only our own checkout.

## Not exercised by the smoke

- the Hugging Face download itself (we used our copy of the same files);
- the full corpus, and the full 578 questions;
- running with no cloud platform;
- the LLM runner's second pass (no passage needed it);
- HippoRAG 2's literal-eval patch. It matters only for HippoRAG 2's own OpenIE, and the smoke's HippoRAG-graph run
  used the unpatched wheel.

## Run it yourself

`code/smoke/smoke.sh <work dir>` runs every step above, from the public files, on the same subset. We ran these steps
one by one as listed. The script gathers them; it has not itself been run end to end.
